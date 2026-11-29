FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends texlive-latex-base texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended lmodern && rm -rf /var/lib/apt/lists/*
RUN kpsewhich lmodern.sty > /dev/null
WORKDIR /work
ENTRYPOINT ["pdflatex"]
