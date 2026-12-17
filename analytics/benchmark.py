"""Compare equivalent pandas and local Spark aggregations, including input read time."""
import argparse
import time
import pandas as pd
from pyspark.sql import SparkSession, functions as F

def benchmark(path):
    spark=SparkSession.builder.master("local[2]").appName("FinSightBenchmark").getOrCreate()
    try:
        start=time.perf_counter()
        p=pd.read_csv(path).groupby("channel").amount_cents.sum().to_dict()
        pandas_seconds=time.perf_counter()-start
        start=time.perf_counter()
        s={r.channel:r.total for r in spark.read.option("header",True).option("inferSchema",True).csv(path).groupBy("channel").agg(F.sum("amount_cents").alias("total")).collect()}
        spark_seconds=time.perf_counter()-start
        if p!=s: raise AssertionError("Aggregation mismatch")
        return {"pandas_seconds":pandas_seconds,"spark_seconds":spark_seconds,"equal":True}
    finally:
        spark.stop()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("csv")
    print(benchmark(p.parse_args().csv))
