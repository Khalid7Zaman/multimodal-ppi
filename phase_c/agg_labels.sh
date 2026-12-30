#!/bin/bash
#SBATCH --job-name=agg_labels
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/agg_labels_%j.log
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
python phase_c/aggregate_labels.py
