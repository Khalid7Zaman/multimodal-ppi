#!/bin/bash
#SBATCH --job-name=pose_tgt
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=04:30:00
#SBATCH --output=/home/zaman/Projects/ppi-data/phase_c/logs/pose_targets_%j.log
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
echo "LIMIT=${LIMIT:-0}  TARGET_OUT=${TARGET_OUT:-pose_targets.csv}"
python phase_c/pose_targets.py
