import pandas as pd
import sqlite3
import time
import os
import logging
import hashlib

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ETLProcessor:
    def __init__(self, data_dir: str, db_path: str):
        self.data_dir = data_dir
        self.db_path = db_path
        self.categories_cache = None
        self.processed_count = 0
        self.errors = []

    def load_categories(self) -> pd.DataFrame:
        """Load category reference data"""
        if self.categories_cache is not None:
            return self.categories_cache

        categories_path = os.path.join(self.data_dir, 'categories.csv')
        try:
            self.categories_cache = pd.read_csv(categories_path)
            logger.info(f"Loaded {len(self.categories_cache)} categories")
            return self.categories_cache
        except Exception as e:
            logger.error(f"Failed to load categories: {e}")
            raise

    def validate_data(self, df: pd.DataFrame, file_name: str) -> pd.DataFrame:
        """Validate data quality and handle errors"""
        original_count = len(df)

        required_cols = ['id', 'col1', 'col2', 'col3']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing required columns in {file_name}: {missing_cols}")

        df = df.drop_duplicates(subset=['id'])

        df = df.dropna(subset=['col1', 'col2'])

        df['col1'] = pd.to_numeric(df['col1'], errors='coerce')
        df['col2'] = pd.to_numeric(df['col2'], errors='coerce')
        df = df.dropna(subset=['col1', 'col2'])

        final_count = len(df)
        if final_count < original_count:
            logger.warning(f"Data validation removed {original_count - final_count} invalid rows from {file_name}")

        return df

    def extract(self, file_path: str) -> pd.DataFrame:
        """Extract data from CSV file with validation"""
        logger.info(f"Extracting {file_path}")
        try:
            df = pd.read_csv(file_path)
            df = self.validate_data(df, os.path.basename(file_path))
            return df
        except Exception as e:
            error_msg = f"Failed to extract {file_path}: {e}"
            logger.error(error_msg)
            self.errors.append(error_msg)
            return pd.DataFrame()

    def transform(self, df: pd.DataFrame, categories: pd.DataFrame) -> pd.DataFrame:
        """Transfom data"""
        logger.info("Transforming data...")

        if 'category_id' in df.columns:
            df = df.merge(categories, on='category_id', how='left')
            df = df[df['active']]

        df['new_col'] = df['col1'] * 2 + df['col2']
        df['processed_text'] = df['col3'].str.upper() + '_PROCESSED'

        df['category_adjusted'] = df['new_col'] * df.get('multiplier', 1.0)
        df['complex_calc'] = (df['category_adjusted'] / df['col1']) ** 2 + df['col2'] / 100.0

        def calculate_hash(row):
            # Convert id to int first to ensure consistent string representation
            id_str = str(int(row['id']))
            category_name_str = str(row.get('category_name', '')) if pd.notna(row.get('category_name')) else ''
            processed_text_str = str(row['processed_text'])
            hash_input = id_str + category_name_str + processed_text_str
            md5_hash = hashlib.md5(hash_input.encode()).hexdigest()
            return int(md5_hash[:15], 16)

        df['hash_value'] = df.apply(calculate_hash, axis=1)

        if 'category_name' in df.columns:
            # Calculate col1_category_avg: mean of col1 per category
            category_stats = df.groupby('category_name')['col1'].mean().reset_index()
            category_stats.columns = ['category_name', 'col1_category_avg']
            df = df.merge(category_stats, on='category_name', how='left')

        return df

    def load(self, df: pd.DataFrame):
        """Load data"""
        if df.empty:
            return

        logger.info(f"Loading {len(df)} rows")
        conn = sqlite3.connect(self.db_path)

        for _, row in df.iterrows():
            try:
                row.to_frame().T.to_sql('processed_data', conn, if_exists='append', index=False)
                self.processed_count += 1
            except Exception as e:
                error_msg = f"Failed to load row {row['id']}: {e}"
                logger.error(error_msg)
                self.errors.append(error_msg)

        conn.close()

    def run_etl(self):
        """Run the complete ETL pipeline with dependencies"""
        start_time = time.time()

        # Step 1: Load reference data first (dependency)
        try:
            categories = self.load_categories()
        except Exception as e:
            logger.error(f"Critical: Cannot load categories: {e}")
            return

        # Clean up existing data
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

        # Step 2: Process data files (no parallelism - bottleneck)
        data_files = [f for f in os.listdir(self.data_dir) if f.endswith('.csv') and f != 'categories.csv']

        for file_name in sorted(data_files):  # Process in order
            file_path = os.path.join(self.data_dir, file_name)
            df = self.extract(file_path)

            if not df.empty:
                df = self.transform(df, categories)
                self.load(df)

        end_time = time.time()

        # Final reporting
        logger.info(f"ETL completed in {end_time - start_time:.2f} seconds")
        logger.info(f"Processed {self.processed_count} total rows")
        if self.errors:
            logger.warning(f"Encountered {len(self.errors)} errors")

def main():
    data_dir = 'data'
    db_path = 'output.db'

    processor = ETLProcessor(data_dir, db_path)
    processor.run_etl()

if __name__ == '__main__':
    main()