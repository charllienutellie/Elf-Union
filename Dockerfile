FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY elf_union/ elf_union/
COPY data/ data/
COPY tests/ tests/
COPY pytest.ini .
ENV ELF_FIXTURES=1
CMD ["python", "-m", "pytest", "-q"]
