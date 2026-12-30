#!/bin/bash
#SBATCH --job-name=ref_chains
#SBATCH --partition=cpu03_192,cpu04_192,cpu05_384,cpu06_192,cpu07_192,cpu08_192
#SBATCH --array=0-19%4
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=48:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/ref_chains_%A_%a.log
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
python phase_c/ref_chains.py
