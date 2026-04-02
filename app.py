from fastapi import FastAPI, Depends
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from contextlib import asynccontextmanager
from datetime import datetime
import logging
import os
import httpx
from urllib.parse import urlparse

# Database setup
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./encar_cars.db')

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if 'sqlite' in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Car(Base):
    __tablename__ = "cars"

    id = Column(Integer, primary_key=True, index=True)
    brand = Column(String, index=True)
    model = Column(String, index=True)
    year = Column(Integer)
    mileage = Column(Integer)
    price = Column(Float)
    price_krw = Column(String)
    photo_url = Column(Text)
    encar_id = Column(String, unique=True, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow)


# Создаем таблицы
Base.metadata.create_all(bind=engine)
print("✅ Database tables created successfully")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from parser import EncarParser

# Добавим клиент для проксирования изображений
image_client = httpx.AsyncClient(timeout=30.0, follow_redirects=True)




async def get_fallback_image(url: str):
    """Возвращает заглушку если фото не загрузилось"""
    # Определяем бренд из URL или возвращаем стандартную заглушку
    fallback_url = "https://placehold.co/600x400/1a1a1a/ff6b00?text=No+Image"

    response = await image_client.get(fallback_url)
    return StreamingResponse(
        response.aiter_bytes(),
        media_type='image/png'
    )
def update_cars_data():
    """Обновление данных из ENCAR (запускается раз в сутки)"""
    logger.info("=" * 50)
    logger.info("🔄 Запуск ежедневного обновления данных из ENCAR")
    logger.info(f"📅 Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    db = SessionLocal()
    parser = None
    try:
        parser = EncarParser()
        cars_data = parser.parse_all_cars()

        if cars_data:
            logger.info(f"📊 Получено {len(cars_data)} автомобилей из API")

            new_count = 0
            update_count = 0

            for car_data in cars_data:
                existing = db.query(Car).filter(Car.encar_id == car_data["encar_id"]).first()

                if existing:
                    existing.brand = car_data["brand"]
                    existing.model = car_data["model"]
                    existing.year = car_data["year"]
                    existing.mileage = car_data["mileage"]
                    existing.price = car_data["price"]
                    existing.price_krw = car_data["price_krw"]
                    existing.photo_url = car_data["photo_url"]
                    existing.updated_at = datetime.utcnow()
                    update_count += 1
                else:
                    new_car = Car(**car_data)
                    db.add(new_car)
                    new_count += 1

            db.commit()
            logger.info(f"✅ Обновление завершено: {new_count} новых, {update_count} обновлено")
        else:
            logger.warning("⚠️ Не удалось получить данные из ENCAR")

    except Exception as e:
        logger.error(f"❌ Ошибка обновления: {e}")
        db.rollback()
    finally:
        if parser:
            parser.close()
        db.close()
        logger.info("=" * 50)


# Настройка шедулера - запуск раз в сутки (каждые 24 часа)
scheduler = BackgroundScheduler()

# Добавляем задачу с интервалом 24 часа
scheduler.add_job(
    update_cars_data,
    trigger=IntervalTrigger(hours=24),
    id='encar_daily_update',
    name='Ежедневное обновление автомобилей из ENCAR',
    replace_existing=True
)


# Для теста можно запустить раз в минуту (раскомментировать для отладки)
# scheduler.add_job(
#     update_cars_data,
#     trigger=IntervalTrigger(minutes=1),
#     id='encar_test_update',
#     name='Тестовое обновление',
#     replace_existing=True
# )
REAL_CAR_IMAGES = {
    # Kia
    'Kia Soul': 'https://images.unsplash.com/photo-1631295868223-63228b10f9e4?w=600',
    'Kia Sportage': 'https://images.unsplash.com/photo-1631295868223-63228b10f9e4?w=600',
    'Kia Sorento': 'https://images.unsplash.com/photo-1631295868223-63228b10f9e4?w=600',
    'Kia K5': 'https://images.unsplash.com/photo-1631295868223-63228b10f9e4?w=600',
    'Kia EV6': 'https://images.unsplash.com/photo-1631295868223-63228b10f9e4?w=600',

    # Hyundai
    'Hyundai Tucson': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Hyundai Santa Fe': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Hyundai Palisade': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Hyundai Sonata': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Hyundai Ioniq 5': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Hyundai Ioniq 6': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',

    # BMW
    'BMW 3 Series': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',
    'BMW 5 Series': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',
    'BMW X5': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',
    'BMW X7': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',
    'BMW M2': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',
    'BMW XM': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',

    # Mercedes-Benz
    'Mercedes-Benz E-Class': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Mercedes-Benz GLE': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Mercedes-Benz GLS': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
    'Mercedes-Benz S-Class': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',

    # Audi
    'Audi A6': 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=600',
    'Audi Q5': 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=600',
    'Audi e-tron': 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=600',

    # Porsche
    'Porsche 911': 'https://images.unsplash.com/photo-1614162692292-7ac56d7f7f1e?w=600',
    'Porsche Cayenne': 'https://images.unsplash.com/photo-1614162692292-7ac56d7f7f1e?w=600',
    'Porsche Panamera': 'https://images.unsplash.com/photo-1614162692292-7ac56d7f7f1e?w=600',

    # Tesla
    'Tesla Model 3': 'https://images.unsplash.com/photo-1617704548623-340376564e68?w=600',
    'Tesla Model Y': 'https://images.unsplash.com/photo-1617704548623-340376564e68?w=600',
    'Tesla Model S': 'https://images.unsplash.com/photo-1617704548623-340376564e68?w=600',

    # Другие марки
    'Volvo XC60': 'https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?w=600',
    'Volvo XC90': 'https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?w=600',
    'Land Rover Defender': 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=600',
    'Ford Mustang': 'https://images.unsplash.com/photo-1580273916550-e323be2ae537?w=600',
    'Ferrari Roma': 'https://images.unsplash.com/photo-1592198084033-ade902d53fb3?w=600',
}
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запускаем шедулер
    scheduler.start()
    logger.info("⏰ Шедулер запущен. Автоматическое обновление каждые 24 часа")

    # Первое обновление при старте
    logger.info("🚀 Выполняем первичное обновление данных...")
    update_cars_data()

    yield

    # Закрываем клиент для изображений
    await image_client.aclose()

    # Останавливаем шедулер
    scheduler.shutdown()
    logger.info("⏰ Шедулер остановлен")


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Создаем директории
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/api/image-proxy")
async def proxy_image(url: str):
    """Прокси для загрузки изображений с ENCAR (обходит hotlink protection)"""
    try:
        # Проверяем, что URL ведет на encar.com
        parsed_url = urlparse(url)
        if 'encar.com' not in parsed_url.netloc:
            return {"error": "Invalid image source"}

        # Добавляем заголовки как у браузера
        headers = {
            'Referer': 'https://www.encar.com/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
            'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
        }

        # Загружаем изображение
        response = await image_client.get(url, headers=headers)

        if response.status_code == 200:
            # Определяем тип контента
            content_type = response.headers.get('content-type', 'image/jpeg')
            return StreamingResponse(
                response.aiter_bytes(),
                media_type=content_type,
                headers={
                    'Cache-Control': 'public, max-age=86400',  # Кэшируем на сутки
                    'Access-Control-Allow-Origin': '*'
                }
            )
        else:
            # Если фото не загрузилось, возвращаем заглушку
            logger.warning(f"Failed to load image: {url}, status: {response.status_code}")
            return await get_fallback_image(url)

    except Exception as e:
        logger.error(f"Proxy error: {e}")
        return await get_fallback_image(url)


@app.get("/", response_class=HTMLResponse)
async def root():
    html_path = os.path.join("templates", "index.html")
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>index.html not found</h1>", status_code=404)


@app.get("/api/cars")
async def get_cars(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    cars = db.query(Car).order_by(Car.id.desc()).offset(skip).limit(limit).all()

    result = []
    for car in cars:
        # Пытаемся найти фото по модели или марке
        model_key = f"{car.brand} {car.model}"
        brand_key = car.brand

        if model_key in REAL_CAR_IMAGES:
            photo_url = REAL_CAR_IMAGES[model_key]
        elif brand_key in REAL_CAR_IMAGES:
            photo_url = REAL_CAR_IMAGES[brand_key]
        else:
            # Фото по умолчанию для марки
            default_images = {
                'Kia': 'https://images.unsplash.com/photo-1631295868223-63228b10f9e4?w=600',
                'Hyundai': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
                'BMW': 'https://images.unsplash.com/photo-1617531653332-bd46c24f2068?w=600',
                'Mercedes-Benz': 'https://images.unsplash.com/photo-1618843479313-40f8afb4b4d6?w=600',
                'Audi': 'https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?w=600',
                'Porsche': 'https://images.unsplash.com/photo-1614162692292-7ac56d7f7f1e?w=600',
                'Tesla': 'https://images.unsplash.com/photo-1617704548623-340376564e68?w=600',
                'Volvo': 'https://images.unsplash.com/photo-1603584173870-7f23fdae1b7a?w=600',
            }
            photo_url = default_images.get(car.brand, 'https://placehold.co/600x400/1a1a1a/ff6b00?text=' + car.brand)

        car_dict = {
            "id": car.id,
            "brand": car.brand,
            "model": car.model,
            "year": car.year,
            "mileage": car.mileage,
            "price": car.price,
            "price_krw": car.price_krw,
            "photo_url": photo_url
        }
        result.append(car_dict)

    return result


@app.get("/api/cars/count")
async def get_cars_count(db: Session = Depends(get_db)):
    count = db.query(Car).count()
    return {"count": count}


@app.post("/api/refresh")
async def refresh_data():
    """Принудительное ручное обновление"""
    from threading import Thread
    thread = Thread(target=update_cars_data)
    thread.start()
    return {"message": "🔄 Обновление данных запущено в фоновом режиме"}


@app.get("/api/scheduler/status")
async def scheduler_status():
    """Проверка статуса шедулера"""
    jobs = scheduler.get_jobs()
    return {
        "scheduler_running": scheduler.running,
        "jobs": [
            {
                "id": job.id,
                "name": job.name,
                "next_run_time": job.next_run_time.strftime("%Y-%m-%d %H:%M:%S") if job.next_run_time else None
            }
            for job in jobs
        ]
    }


if __name__ == "__main__":
    import uvicorn

    print("\n" + "=" * 60)
    print("🚗 ENCAR Parser with Scheduler")
    print("📍 http://localhost:8000")
    print("⏰ Автоматическое обновление: каждые 24 часа")
    print("🔄 Ручное обновление: кнопка 'Обновить' на сайте")
    print("=" * 60 + "\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)