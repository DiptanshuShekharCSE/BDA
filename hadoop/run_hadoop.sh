#!/bin/bash

echo "=== Step 1: Putting dataset into HDFS ==="
hdfs dfs -mkdir -p /bda/music/input
hdfs dfs -put ../../dataset.csv /bda/music/input/dataset.csv

echo "=== Step 2: Running MapReduce Job ==="
hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
  -input /bda/music/input/dataset.csv \
  -output /bda/music/output \
  -mapper mapper.py \
  -reducer reducer.py \
  -file mapper.py \
  -file reducer.py

echo "=== Step 3: Getting Results ==="
hdfs dfs -cat /bda/music/output/part-00000 > hadoop_output.txt
echo "Done! Results saved to hadoop_output.txt"