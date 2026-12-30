#!/bin/bash
#SBATCH --job-name=dock_table
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/dock_table_%j.log
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
python phase_c/dock_training_table.py
