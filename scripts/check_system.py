import os
import sys
import logging

sys.path.insert(0, '/opt/airflow')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_environment():
    logger.info("Проверка переменных окружения...")
    required = ['KAITEN_BASE_URL', 'KAITEN_API_TOKEN', 'POSTGRES_HOST']
    missing = []
    for var in required:
        value = os.getenv(var)
        if not value:
            missing.append(var)
        else:
            display = value[:10] + '...' if var == 'KAITEN_API_TOKEN' else value
            logger.info(f"  {var}: {display}")
    if missing:
        logger.error(f"Отсутствуют: {', '.join(missing)}")
        return False
    logger.info("Все переменные установлены")
    return True

def check_imports():
    logger.info("Проверка импортов...")
    try:
        from src.connectors.kaiten_api import KaitenAPIClient
        logger.info("KaitenAPIClient OK")
        from src.connectors.postgres_connector import PostgresConnector
        logger.info("PostgresConnector OK")
        from src.pipelines import KaitenPipeline
        logger.info("KaitenPipeline OK")
        return True
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        return False

def check_api():
    logger.info("Проверка API...")
    try:
        from src.connectors.kaiten_api import KaitenAPIClient
        client = KaitenAPIClient()
        spaces = client.get_spaces()
        logger.info(f"API OK. Пространств: {len(spaces)}")
        return True
    except Exception as e:
        logger.error(f"API ошибка: {e}")
        return False

def check_db():
    logger.info("Проверка БД...")
    try:
        from src.connectors.postgres_connector import PostgresConnector
        db = PostgresConnector()
        session = db.get_session()
        session.execute("SELECT 1")
        logger.info("БД подключена")
        session.close()
        return True
    except Exception as e:
        logger.error(f"БД ошибка: {e}")
        return False

def main():
    logger.info("=" * 50)
    logger.info("ПРОВЕРКА СИСТЕМЫ")
    logger.info("=" * 50)
    results = {
        'environment': check_environment(),
        'imports': check_imports(),
        'api': check_api(),
        'database': check_db()
    }
    logger.info("=" * 50)
    logger.info("РЕЗУЛЬТАТЫ")
    logger.info("=" * 50)
    for check, status in results.items():
        logger.info(f"  {check}: {'OK' if status else 'FAIL'}")
    success = all(results.values())
    logger.info(f"\n{'SUCCESS' if success else 'FAILED'}")
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
