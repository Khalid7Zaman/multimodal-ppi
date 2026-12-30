#!/usr/bin/env bash
#SBATCH --job-name=emb_dock
#SBATCH --partition=gpu_6000D,gpu_3080ti_short,gpu_5070ti
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=03:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/emb_dockest_%j.log
eval "$(conda shell.bash hook)"; conda activate esmc
cd /home/zaman/Projects/PPI_Project/multimodal-ppi
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
PC=/home/zaman/Projects/PPI_Project/ppi-data/phase_c
python phase_c/embed_proteins.py --fasta $PC/docking_proteins.fasta --out $PC/emb_docking
ls -l $PC/emb_docking.npy $PC/emb_docking.ids.txt
