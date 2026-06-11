FROM python:3.12-slim

WORKDIR /app

# Wheels pré-baixados localmente — sem acesso à internet no build
COPY packages/ /tmp/packages/

# Patch toto-2 wheel: troca a dep de URL git por nome simples (não precisa de git no container)
RUN python3 -c "\
import zipfile, os;\
whl='/tmp/packages/toto_2-2.0.0-py3-none-any.whl';\
z=zipfile.ZipFile(whl,'r'); files={n:z.read(n) for n in z.namelist()}; z.close();\
mk=next(k for k in files if k.endswith('/METADATA'));\
meta=files[mk].decode();\
meta=meta.replace('dd-unit-scaling @ git+https://github.com/DataDog/toto.git#subdirectory=dd_unit_scaling','dd-unit-scaling>=0.1.0');\
files[mk]=meta.encode();\
z2=zipfile.ZipFile(whl+'.new','w',zipfile.ZIP_DEFLATED); [z2.writestr(n,d) for n,d in files.items()]; z2.close();\
os.replace(whl+'.new',whl);\
print('toto-2 wheel patched')"

RUN pip install --no-cache-dir --no-index --find-links /tmp/packages/ \
    psycopg2-binary \
    "fastapi>=0.110" \
    "uvicorn[standard]>=0.27" \
    toto-2 \
    && rm -rf /tmp/packages/

# Copiar código da aplicação
COPY app/ app/

# Cache do HuggingFace dentro do container (montado como volume no docker-compose)
ENV HF_HOME=/app/.hf_cache

# Porta exposta
EXPOSE 8000

# CMD omitido: comando definido no docker-compose.yml
