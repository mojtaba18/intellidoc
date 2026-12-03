# Download and inspect CUAD v1

## Download the master CSV (recommended first step)

The master clauses CSV is approximately 4 MB and contains one row per contract, with paired context/answer columns for the 41 categories. It is the fastest starting point for the initial category coverage audit.

### Windows PowerShell

Run from the IntelliDoc repository root:

```powershell
New-Item -ItemType Directory -Force datasets/raw | Out-Null
curl.exe -L "https://huggingface.co/datasets/theatticusproject/cuad/resolve/main/CUAD_v1/master_clauses.csv" -o "datasets/raw/master_clauses.csv"
python scripts/inspect_cuad.py datasets/raw/master_clauses.csv
```

### macOS / Linux

```bash
mkdir -p datasets/raw
curl -L "https://huggingface.co/datasets/theatticusproject/cuad/resolve/main/CUAD_v1/master_clauses.csv" -o datasets/raw/master_clauses.csv
python scripts/inspect_cuad.py datasets/raw/master_clauses.csv
```

The script prints aggregate statistics only; it does not print contract text.

## Optional JSON download

For paragraph-level span evaluation, download the SQuAD-style JSON separately:

```powershell
curl.exe -L "https://huggingface.co/datasets/theatticusproject/cuad/resolve/main/CUAD_v1/CUAD_v1.json" -o "datasets/raw/CUAD_v1.json"
python scripts/inspect_cuad.py datasets/raw/CUAD_v1.json
```

The JSON file is about 40 MB. Do not download it for the first category screening; start with the smaller CSV.

## Data handling

- Raw data belongs under `datasets/raw/`, which is excluded from Git.
- Do not upload CUAD contracts, excerpts, or derived raw text to the public repository.
- Keep aggregate reports separate from raw data and review them before committing.
- Review the dataset card and underlying-contract rights before any redistribution or commercial reuse.
