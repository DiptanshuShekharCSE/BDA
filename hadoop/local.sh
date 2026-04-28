#!/bin/bash
echo "Running MapReduce locally..."
cd ..
cat dataset.csv | python3 hadoop/mapper.py | sort | python3 hadoop/reducer.py > hadoop/hadoop_output.txt
echo "Done! Check hadoop/hadoop_output.txt"