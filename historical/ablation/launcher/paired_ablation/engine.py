"""Read-only adapter to the qualified 5.42.95 Stage 1 engine."""
import copy
import json
from pathlib import Path
import time
from types import SimpleNamespace
from .core import Blocked, digest, read, write, immutable, envelope, sealed, now

def plain(x):
    if x is None or isinstance(x,(str,int,float,bool,list,dict)):return x
    if hasattr(x,'model_dump'):return x.model_dump(mode='json')
    if hasattr(x,'to_dict'):return x.to_dict()
    return str(x)

class JournalClient:
    """Saves request intent before networking, and complete responses before parsing.

    An unresolved physical delivery is never silently repeated. Internal provider
    retries retain their native metadata. Token reservations are conservative
    operational bounds, not measured billed usage.
    """
    def __init__(self,delegate,directory,study):
        self.delegate=delegate;self.directory=Path(directory)/'calls';self.study=study;self.index=0
        self.last_response=None;self.last_request_metadata={};self.default_config=delegate.default_config
        self.no_schema_json_transport=delegate.no_schema_json_transport
    def complete(self,*args,**kwargs):
        names=('system_prompt','user_prompt','config','json_schema','schema_name','json_object_mode')
        request=dict(zip(names,args));request.update(kwargs)
        cfg=request.get('config') or self.default_config
        frozen={k:plain(v) for k,v in request.items() if k!='config'}
        frozen['config']=dict(model=cfg.model,temperature=cfg.temperature,max_output_tokens=cfg.max_output_tokens,reasoning_effort=cfg.reasoning_effort)
        self.index+=1;directory=self.directory/f'{self.index:04d}';directory.mkdir(parents=True,exist_ok=True)
        immutable(directory/'request.json',envelope(frozen));result_path=directory/'response.json'
        if result_path.exists():
            result=sealed(result_path);self.last_response=result['raw_response'];self.last_request_metadata=result['request_metadata']
            from hlrd_safe.llm.openai_client import LLMTextResponse
            return LLMTextResponse(text=result['text'],model=result['model'],raw_response=self.last_response)
        receipt=directory/'delivery.json'
        if receipt.exists():raise Blocked('Unresolved/failed provider delivery. No automatic resend: '+str(directory))
        budget=0
        for p in list(self.study.root.glob('candidates/*/operations/*/calls/*/delivery.json'))+list(self.study.root.glob('candidates/*/operations/*/calls/*/attempts/*.json')):
            budget+=read(p).get('accounted_tokens',read(p).get('reserved_tokens',0))
        # UTF-8 prompt/schema bytes plus output cap, multiplied for native retries.
        prompt_bytes=len(json.dumps(frozen,ensure_ascii=False).encode())
        reserve=(prompt_bytes+cfg.max_output_tokens+4096)*3
        if budget+reserve>self.study.manifest['token_ceiling']:raise Blocked('Study token ceiling would be exceeded by conservative request reservation. No request sent.')
        write(receipt,{'status':'IN_FLIGHT','started_at':now(),'request_sha256':digest(frozen),'reserved_tokens':reserve,'accounted_tokens':reserve})
        start=time.monotonic();self.delegate.last_response=None
        try:
            response=self.delegate.complete(*args,**kwargs)
        except Exception as exc:
            write(receipt,{'status':'DELIVERY_FAILED_OR_UNKNOWN','request_sha256':digest(frozen),'reserved_tokens':reserve,'accounted_tokens':reserve,'exception_type':type(exc).__name__,'message':str(exc),'request_metadata':plain(self.delegate.last_request_metadata),'elapsed_seconds':time.monotonic()-start})
            raise
        raw=plain(response.raw_response);meta=plain(self.delegate.last_request_metadata)
        usage=raw.get('usage') if isinstance(raw,dict) else None
        measured=None
        if isinstance(usage,dict) and isinstance(usage.get('input_tokens'),int) and isinstance(usage.get('output_tokens'),int):
            measured={'input_tokens':usage['input_tokens'],'output_tokens':usage['output_tokens'],'total_tokens':usage.get('total_tokens',usage['input_tokens']+usage['output_tokens'])}
        result={'text':response.text,'model':response.model,'raw_response':raw,'request_metadata':meta,'usage':measured,'elapsed_seconds':time.monotonic()-start}
        immutable(result_path,envelope(result))
        # Retain reservation if retry attempts may have unreported usage.
        attempts=meta.get('provider_transport_attempt_count',1) if isinstance(meta,dict) else 1
        accounted=measured['total_tokens'] if measured is not None and attempts==1 else reserve
        write(receipt,{'status':'RESPONSE_SAVED','request_sha256':digest(frozen),'reserved_tokens':reserve,'accounted_tokens':accounted,'measured_terminal_usage':measured,'transport_usage_complete':measured is not None and attempts==1,'request_metadata':meta,'elapsed_seconds':result['elapsed_seconds']})
        self.last_response=raw;self.last_request_metadata=meta
        return response
    def complete_json(self,system_prompt,user_prompt,config=None,json_schema=None,schema_name='hlrd_safe_json_output'):
        from hlrd_safe.llm.openai_client import parse_json_from_text
        response=self.complete(system_prompt=system_prompt,user_prompt=user_prompt,config=config,json_schema=json_schema,schema_name=schema_name,json_object_mode=json_schema is None and self.no_schema_json_transport=='json_object')
        return parse_json_from_text(response.text)

class NativeEngine:
    def __init__(self,manifest):
        from hlrd_safe.llm.openai_client import OpenAILLMClient,LLMCallConfig
        self.config=LLMCallConfig(model=manifest['model'],temperature=None,max_output_tokens=manifest['max_output_tokens'],reasoning_effort=manifest['reasoning_effort'])
        self.delegate=OpenAILLMClient(default_config=self.config,base_url=manifest['provider_base_url'])
        self.manifest=manifest;self.client=None
    def begin(self,directory,study):self.client=JournalClient(self.delegate,directory,study)
    def handlers(self,cid):
        from hlrd_safe.orchestration.stage1_workflow import Stage1WorkflowDependencies,build_stage1_handlers
        return build_stage1_handlers(Stage1WorkflowDependencies(llm_client=self.client,grounding_builder=lambda p:None,llm_config=self.config,formulation_id=cid))
    def state(self,cid,context,saved=None):
        from hlrd_safe.pipeline.state import HLRDSafeState
        state=HLRDSafeState(run_id=cid,pir=copy.deepcopy(context['pir']),grounded_pir=copy.deepcopy(context['pir']),grounded_context=copy.deepcopy(context['grounded_context']))
        if saved:
            for k in ('formulation','formulation_plan','semantic_report','structural_report','verification_metrics','formulation_package','repair_attempts','representation_normalization_events'):
                if k in saved:setattr(state,k,copy.deepcopy(saved[k]))
        return state
    def assemble(self,cid,context,saved=None):
        state=self.state(cid,context,saved);handlers=self.handlers(cid)
        handlers['check_pir_context_compatibility'](state,{}) if 'check_pir_context_compatibility' in handlers else handlers['check_compatibility'](state,{})
        if state.pir_context_compatibility.get('status')!='PASS':raise Blocked('Frozen PIR/context compatibility failed.')
        handlers['compile_formulation_package'](state,{})
        return state,handlers
    def assess(self,state,handlers):
        from hlrd_safe.hitl.human_readable_formulation import build_human_readable_formulation
        handlers['verify_semantics'](state,{})
        handlers['verify_structure'](state,{})
        human=build_human_readable_formulation(state.formulation,semantic_report=state.semantic_report,structural_report=state.structural_report)
        metrics=state.verification_metrics or {}
        # Official metrics are already percentages; retain the denominator/report verbatim.
        assessment={'automatic_pass':state.semantic_report.get('status')=='PASS' and state.structural_report.get('status')=='PASS' and human.status=='PASS' and metrics.get('acceptance_decision')=='PASS','semantic_status':state.semantic_report.get('status'),'structural_status':state.structural_report.get('status'),'rendering_status':human.status,'rendering_errors':plain(human.errors),'cvr_percent':metrics.get('cvr'),'metrics':metrics}
        result={k:copy.deepcopy(getattr(state,k)) for k in ('formulation','formulation_plan','semantic_report','structural_report','verification_metrics','repair_attempts','representation_normalization_events')}
        result['assessment']=assessment
        return result
    def unavailable(self,phase,exc,saved=None):
        return {'available':False,'formulation':None,'formulation_plan':(saved or {}).get('formulation_plan'),'repair_attempts':copy.deepcopy((saved or {}).get('repair_attempts',[])),'assessment':{'automatic_pass':False,'cvr_percent':None,'semantic_status':'NOT_EVALUABLE','structural_status':'NOT_EVALUABLE','rendering_status':'NOT_AVAILABLE'},'candidate_delivery_failure':{'phase':phase,'type':type(exc).__name__,'message':str(exc)}}
    def plan(self,cid,context):
        state,handlers=self.assemble(cid,context)
        from hlrd_safe.agents.formulation_agent import run_formulation_planning_agent
        from hlrd_safe.llm.openai_client import LLMJSONDecodeError
        try:
            result=run_formulation_planning_agent(pir=state.pir,context_summary=state.grounded_context,llm_client=self.client,config=self.config,compatibility_certificate=state.pir_context_compatibility,formulation_package=state.formulation_package)
        except LLMJSONDecodeError as exc:return self.unavailable('planning',exc)
        if result.plan.get('status')!='PASS':return self.unavailable('planning',ValueError('Coverage plan failed after its bounded refinement.'))
        return {'formulation_plan':result.plan}
    def generate(self,cid,context,plan):
        if plan.get('available') is False:return plan
        state,handlers=self.assemble(cid,context,plan)
        from pydantic import ValidationError
        from hlrd_safe.agents.formulation_agent import FormulationAgentError
        from hlrd_safe.llm.openai_client import LLMJSONDecodeError
        try:
            handlers['generate_formulation'](state,{})
            return self.assess(state,handlers)
        except (ValidationError,FormulationAgentError,LLMJSONDecodeError) as exc:return self.unavailable('initial',exc,plan)
    def repair(self,cid,context,saved,human):
        state,handlers=self.assemble(cid,context,saved)
        if human:
            state.hitl_decision={'expert_decision':'NEEDS_REVISION','decision':'NEEDS_REVISION','expert_name':human['reviewer_name'],'reviewer_role':human['reviewer_role'],'comments':human.get('comments',''),'issues':human['issues'],'required_revisions':human['required_revisions']}
        from pydantic import ValidationError
        from hlrd_safe.agents.formulation_agent import FormulationAgentError
        from hlrd_safe.llm.openai_client import LLMJSONDecodeError
        try:
            handlers['repair_formulation'](state,{})
            return self.assess(state,handlers)
        except (ValidationError,FormulationAgentError,LLMJSONDecodeError) as exc:
            result=self.unavailable('repair',exc,saved)
            result['repair_attempts'].append({'human_feedback':human,'repair_engine':'failed_candidate_delivery','mathematical_content_changed':None})
            return result
    def dossier(self,path,review):
        from hlrd_safe.hitl.dossier_builder import build_hitl_dossier
        state=review['state'];ctx=review['grounding']
        if state.get('available') is False:
            Path(path).write_text('# No evaluable formulation delivered\n\n'+json.dumps(state,indent=2)+'\n\nRecord REJECTED. This is not evidence of mathematical invalidity. No replacement draw is allowed.')
            return
        dossier=build_hitl_dossier(pir_summary=ctx['pir'],instance_context_summary=ctx['grounded_context'],alignment_certificate_summary={'status':'PASS'},symbolic_formulation_summary=state['formulation'],semantic_report=state['semantic_report'],structural_report=state['structural_report'],review_context={'automatic_formulation_repairs':sum(not r.get('human_feedback') for r in state.get('repair_attempts',[])),'human_guided_repairs':sum(bool(r.get('human_feedback')) for r in state.get('repair_attempts',[]))})
        suffix='\n\n## Review binding\n\n'+json.dumps({k:review[k] for k in ('candidate_id','phase','formulation_sha256','A2_history_sha256','reviewed_state_sha256')},indent=2)
        suffix+='\n\n## Exact A2 history and candidate evidence\n\nThe A2 branch file and operation artifacts are beside this review under the candidate directory. A2+ results are excluded from this dossier.\n'
        from hlrd_safe.hitl.human_readable_formulation import build_human_readable_formulation
        from .core import sealed
        candidate_dir=Path(path).parents[1]
        for label,artifact in [('initial',candidate_dir/'initial.json')]+[(name,candidate_dir/'operations'/name/'result.json') for name in ('auto_1','auto_2')]:
            if artifact.exists():
                historical=sealed(artifact)
                suffix+='\n\n## A2 history: '+label+'\n\nFormulation SHA256: '+digest(historical.get('formulation'))+'\n\n'
                if historical.get('formulation'):
                    suffix+=build_human_readable_formulation(historical['formulation'],semantic_report=historical.get('semantic_report'),structural_report=historical.get('structural_report')).markdown
                suffix+='\n\nAssessment: '+json.dumps(historical.get('assessment'),ensure_ascii=False)+'\n'
        Path(path).write_text(dossier+suffix)
