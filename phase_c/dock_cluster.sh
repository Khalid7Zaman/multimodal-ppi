#!/bin/bash
#SBATCH --job-name=dock_clust
#SBATCH --partition=cpu01_96_short,cpu02_192_short
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/home/zaman/Projects/PPI_Project/ppi-data/phase_c/logs/dock_clust_%j.log
PC=/home/zaman/Projects/PPI_Project/ppi-data/phase_c
TMP=$PC/mmseqs_tmp_dock
mkdir -p $TMP
mmseqs easy-cluster $PC/union_dock_deleak.fasta $PC/dock_clust_id0.3 $TMP \
  --min-seq-id 0.3 -c 0.8 --cov-mode 0 -v 1
rm -rf $TMP
wc -l $PC/dock_clust_id0.3_cluster.tsv
