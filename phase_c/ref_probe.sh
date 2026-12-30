#!/bin/bash
#SBATCH --job-name=ref_probe
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/ref_probe_%j.log
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
python phase_c/ref_probe.py
