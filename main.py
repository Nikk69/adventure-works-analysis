"""Run the full pipeline: ETL (clean + transform + merge) -> analysis (KPIs, reports, charts)."""
from src import analysis, etl_pipeline

if __name__ == "__main__":
    etl_pipeline.run()
    analysis.run()
