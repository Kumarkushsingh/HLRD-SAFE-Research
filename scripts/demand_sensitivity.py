"""Run the M2 demand-sensitivity experiment through the common reviewer setup."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT))
from reviewer96.sensitivity import main
if __name__=='__main__':
    raise SystemExit(main())
