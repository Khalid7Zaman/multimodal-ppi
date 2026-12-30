#!/bin/bash
#SBATCH --job-name=ref_test
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/ref_test_%j.log
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
NT=1000 TI=0 python phase_c/ref_chains.py
