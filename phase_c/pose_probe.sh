#!/bin/bash
#SBATCH --job-name=pose_probe
#SBATCH --partition=cpu01_96_short
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/home/zaman/Projects/ppi-data/phase_c/logs/pose_probe_%j.log
mkdir -p /home/zaman/Projects/ppi-data/phase_c/logs
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
python phase_c/pose_target_probe.py
