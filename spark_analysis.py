from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, avg, count, when, round as spark_round,
    desc, split, trim, floor
)
from pyspark.sql.types import StringType
from pyspark.sql.functions import udf
import os

print("="*50)
print("STARTING SPARK ANALYSIS")
print("="*50)

spark = SparkSession.builder \
    .appName("MusicStreamingAnalysis") \
    .master("local[*]") \
    .config("spark.driver.memory", "2g") \
    .getOrCreate()

spark.sparkContext.setLogLevel("ERROR")
print("Spark Session created successfully!")
print(f"Spark version: {spark.version}")

print("\nLoading dataset...")
df = spark.read.csv(
    "dataset.csv",
    header=True,
    inferSchema=True,
    multiLine=True,
    quote='"',
    escape='"'
)

print(f"Dataset loaded: {df.count()} rows, {len(df.columns)} columns")

df.printSchema()
df.select("popularity").show(10, False)

numeric_cols = ["popularity", "danceability", "energy", "valence", "acousticness", "tempo", "loudness"]

for c in numeric_cols:
    df = df.withColumn(c, col(c).cast("double"))

df = df.na.drop(subset=numeric_cols)

os.makedirs("spark_results", exist_ok=True)

print("\nRunning Analysis 1: Genre Popularity...")
genre_popularity = df.groupBy("track_genre") \
    .agg(
        spark_round(avg("popularity"), 2).alias("avg_popularity"),
        spark_round(avg("danceability"), 3).alias("avg_danceability"),
        spark_round(avg("energy"), 3).alias("avg_energy"),
        spark_round(avg("valence"), 3).alias("avg_valence"),
        spark_round(avg("acousticness"), 3).alias("avg_acousticness"),
        count("*").alias("track_count")
    ) \
    .orderBy(desc("avg_popularity"))

genre_popularity.toPandas().to_csv("spark_results/genre_popularity.csv", index=False)
genre_popularity.show(10)

print("\nRunning Analysis 2: Mood Classification...")
df_mood = df.withColumn("mood",
    when((col("valence") > 0.5) & (col("energy") > 0.5), "Happy/Energetic")
    .when((col("valence") > 0.5) & (col("energy") <= 0.5), "Happy/Calm")
    .when((col("valence") <= 0.5) & (col("energy") > 0.5), "Angry/Intense")
    .otherwise("Sad/Melancholic")
)

mood_stats = df_mood.groupBy("mood") \
    .agg(
        count("*").alias("track_count"),
        spark_round(avg("popularity"), 2).alias("avg_popularity")
    ) \
    .orderBy(desc("track_count"))

mood_stats.toPandas().to_csv("spark_results/mood_stats.csv", index=False)
mood_stats.show()

print("\nRunning Analysis 3: Top Artists...")
df_artist = df.withColumn(
    "primary_artist",
    trim(split(col("artists"), ";")[0])
)

top_artists = df_artist.groupBy("primary_artist") \
    .agg(
        spark_round(avg("popularity"), 2).alias("avg_popularity"),
        count("*").alias("track_count")
    ) \
    .orderBy(desc("avg_popularity")) \
    .limit(50)

top_artists.toPandas().to_csv("spark_results/top_artists.csv", index=False)
top_artists.show(10)

print("\nRunning Analysis 4: Explicit Analysis...")
explicit_analysis = df.groupBy("explicit") \
    .agg(
        spark_round(avg("popularity"), 2).alias("avg_popularity"),
        spark_round(avg("danceability"), 3).alias("avg_danceability"),
        spark_round(avg("energy"), 3).alias("avg_energy"),
        count("*").alias("track_count")
    )

explicit_analysis.toPandas().to_csv("spark_results/explicit_analysis.csv", index=False)
explicit_analysis.show()

print("\nRunning Analysis 5: Key Distribution...")

key_names = {
    -1: "None", 0: "C", 1: "C#", 2: "D", 3: "D#",
    4: "E", 5: "F", 6: "F#", 7: "G", 8: "G#",
    9: "A", 10: "A#", 11: "B"
}

from pyspark.sql.functions import when

df_key = df.withColumn("key_name",
    when(col("key") == -1, "None")
    .when(col("key") == 0, "C")
    .when(col("key") == 1, "C#")
    .when(col("key") == 2, "D")
    .when(col("key") == 3, "D#")
    .when(col("key") == 4, "E")
    .when(col("key") == 5, "F")
    .when(col("key") == 6, "F#")
    .when(col("key") == 7, "G")
    .when(col("key") == 8, "G#")
    .when(col("key") == 9, "A")
    .when(col("key") == 10, "A#")
    .when(col("key") == 11, "B")
    .otherwise("Unknown")
)

key_dist = df_key.groupBy("key_name") \
    .agg(count("*").alias("track_count")) \
    .orderBy(desc("track_count"))

key_dist.toPandas().to_csv("spark_results/key_distribution.csv", index=False)
key_dist.show()

print("\nRunning Analysis 6: Duration Distribution...")

df_dur = df.withColumn("dur_min", col("duration_ms") / 60000)

df_dur = df_dur.withColumn("duration_bucket",
    when(col("dur_min") < 2, "Less than 2 min")
    .when(col("dur_min") < 3, "2-3 min")
    .when(col("dur_min") < 4, "3-4 min")
    .when(col("dur_min") < 5, "4-5 min")
    .when(col("dur_min") < 7, "5-7 min")
    .when(col("dur_min") < 10, "7-10 min")
    .otherwise("More than 10 min")
)

dur_dist = df_dur.groupBy("duration_bucket") \
    .agg(count("*").alias("track_count")) \
    .orderBy(desc("track_count"))

dur_dist.toPandas().to_csv("spark_results/duration_distribution.csv", index=False)
dur_dist.show()

print("\nRunning Analysis 7: Major vs Minor Mode...")

mode_analysis = df.withColumn(
    "mode_name",
    when(col("mode") == 1, "Major").otherwise("Minor")
).groupBy("mode_name") \
 .agg(
    spark_round(avg("popularity"), 2).alias("avg_popularity"),
    count("*").alias("track_count")
)

mode_analysis.toPandas().to_csv("spark_results/mode_analysis.csv", index=False)
mode_analysis.show()

print("\nRunning Analysis 8: High Popularity Tracks Analysis...")

high_pop = df.filter(col("popularity") >= 70) \
    .agg(
        spark_round(avg("danceability"), 3).alias("avg_danceability"),
        spark_round(avg("energy"), 3).alias("avg_energy"),
        spark_round(avg("valence"), 3).alias("avg_valence"),
        spark_round(avg("acousticness"), 3).alias("avg_acousticness"),
        spark_round(avg("tempo"), 1).alias("avg_tempo"),
        spark_round(avg("loudness"), 2).alias("avg_loudness"),
        count("*").alias("track_count")
    )

high_pop.toPandas().to_csv("spark_results/high_popularity_features.csv", index=False)
high_pop.show()

print("\n" + "="*50)
print("ALL SPARK ANALYSES COMPLETE!")
print("Results saved in spark_results/ folder")
print("="*50)

spark.stop()