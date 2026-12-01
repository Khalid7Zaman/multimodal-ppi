#!/bin/bash
#SBATCH --job-name=contamination
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=16
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/home/zaman/Projects/multimodal-ppi/phase_c/contamination_%j.log
export OMP_NUM_THREADS=16
python /home/zaman/Projects/multimodal-ppi/phase_c/teacher_contamination.py \
  --out_dir /home/zaman/Projects/ppi-data/phase_c/contamination \
  --threads 16
