#!/bin/bash
# lists the complete models that you can read, with their size (nothing is changed)
for r in /scratch/project_2022146 /projappl/project_2022146 /scratch/project_2022302/spd/hf /scratch/project_2022746/oracle/hf /scratch/project_2023266 /scratch/project_2021867; do
  find "$r" -maxdepth 8 -name config.json -not -path "*/venv*" -not -path "*/site-packages/*" 2>/dev/null | while read -r c; do d=$(dirname "$c"); ls "$d"/*.safetensors >/dev/null 2>&1 && echo "$(du -shL "$d" 2>/dev/null | cut -f1)  $d"; done
done | sort -u
