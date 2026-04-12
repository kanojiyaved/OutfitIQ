import os
import psycopg2
from psycopg2.extras import execute_values
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/outfitiq")

class PostgresWriterPipeline:
    """
    Stage 2: Batch upsert cleaned items into PostgreSQL.
    Deduplicates by (name, brand) pair using ON CONFLICT.
    """

    BATCH_SIZE = 100

    def __init__(self):
        self.conn = None
        self._buffer = []

    def open_spider(self, spider):
        try:
            self.conn = psycopg2.connect(DATABASE_URL)
            self.conn.autocommit = True
            logger.info("[PostgresWriter] Connected to PostgreSQL")
        except Exception as e:
            logger.error(f"[PostgresWriter] Failed to connect: {e}")
            raise

    def process_item(self, item, spider):
        self._buffer.append(item)
        if len(self._buffer) >= self.BATCH_SIZE:
            self._flush()
        return item

    def close_spider(self, spider):
        if self._buffer:
            self._flush()
        if self.conn:
            self.conn.close()
        logger.info("[PostgresWriter] Connection closed")

    def _flush(self):
        if not self._buffer:
            return

        cursor = self.conn.cursor()
        
        # Prepare data for execute_values
        # (name, brand, category, gender, price, currency, image_url, buy_url, occasions, style_tags, colors, rating)
        data = []
        for item in self._buffer:
            # Convert lists to JSON string for Postgres JSONB columns
            import json
            data.append((
                item["name"],
                item["brand"],
                item["category"],
                item["gender"],
                item["price"],
                item["currency"],
                item.get("image_url", ""),
                item.get("buy_url", ""),
                json.dumps(item.get("occasions", [])),
                json.dumps(item.get("style_tags", [])),
                json.dumps(item.get("colors", [])),
                item.get("rating", 3.5)
            ))

        sql = """
            INSERT INTO product (
                name, brand, category, gender, price, currency, 
                image_url, buy_url, occasions, style_tags, colors, rating
            ) VALUES %s
            ON CONFLICT (name, brand) DO UPDATE SET
                category = EXCLUDED.category,
                gender = EXCLUDED.gender,
                price = EXCLUDED.price,
                currency = EXCLUDED.currency,
                image_url = EXCLUDED.image_url,
                buy_url = EXCLUDED.buy_url,
                occasions = EXCLUDED.occasions,
                style_tags = EXCLUDED.style_tags,
                colors = EXCLUDED.colors,
                rating = EXCLUDED.rating
        """

        try:
            execute_values(cursor, sql, data)
            logger.info(f"[PostgresWriter] Flushed {len(data)} items to PostgreSQL")
        except Exception as e:
            logger.error(f"[PostgresWriter] Error flushing items: {e}")
            self.conn.rollback()
        finally:
            cursor.close()

        self._buffer.clear()
