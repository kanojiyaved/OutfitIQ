# Smart Outfit Recommendation Platform — Folder Structure

```
smart-outfit-platform/
├── frontend/                          # Next.js 14 App
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx                   # Landing / Wizard entry
│   │   ├── results/page.tsx           # Outfit results
│   │   ├── dashboard/page.tsx         # User saved outfits
│   │   └── api/                       # Next.js route handlers (BFF)
│   │       ├── recommend/route.ts
│   │       └── auth/[...nextauth]/route.ts
│   ├── components/
│   │   ├── OutfitWizard/
│   │   │   ├── BudgetSlider.tsx
│   │   │   ├── OccasionPicker.tsx
│   │   │   ├── StylePreferences.tsx
│   │   │   └── WizardStepper.tsx
│   │   ├── OutfitCard/
│   │   │   ├── OutfitCard.tsx
│   │   │   ├── ProductChip.tsx
│   │   │   └── BuyLinks.tsx
│   │   └── ui/
│   │       ├── Button.tsx
│   │       ├── Slider.tsx
│   │       └── Badge.tsx
│   ├── lib/
│   │   ├── api.ts                     # Axios client
│   │   └── utils.ts
│   ├── styles/
│   │   └── globals.css
│   ├── public/
│   ├── next.config.js
│   ├── tailwind.config.js
│   └── package.json
│
├── backend/                           # FastAPI Python service
│   ├── app/
│   │   ├── main.py                    # FastAPI app entry
│   │   ├── config.py
│   │   ├── routers/
│   │   │   ├── recommend.py           # /api/recommend
│   │   │   ├── products.py            # /api/products
│   │   │   ├── users.py               # /api/users
│   │   │   └── scraper.py             # /api/scraper/trigger
│   │   ├── services/
│   │   │   ├── recommendation_engine.py
│   │   │   ├── budget_allocator.py
│   │   │   ├── outfit_composer.py
│   │   │   └── product_cache.py
│   │   ├── models/
│   │   │   ├── product.py             # Pydantic schemas
│   │   │   ├── outfit.py
│   │   │   └── user.py
│   │   └── database/
│   │       ├── mongo.py
│   │       └── redis_client.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── ml/                                # ML pipeline (standalone)
│   ├── data/
│   │   ├── raw/                       # Scraped raw JSONs
│   │   └── processed/                 # Cleaned datasets
│   ├── notebooks/
│   │   ├── 01_eda.ipynb
│   │   ├── 02_feature_engineering.ipynb
│   │   └── 03_model_training.ipynb
│   ├── src/
│   │   ├── features.py                # Feature engineering
│   │   ├── train.py                   # Training script
│   │   ├── evaluate.py
│   │   └── infer.py                   # Inference utils
│   ├── models/
│   │   ├── content_filter.pkl         # Saved sklearn model
│   │   └── embeddings.npy             # Product embeddings
│   └── requirements.txt
│
├── scraper/                           # Web scraping service
│   ├── spiders/
│   │   ├── zara_spider.py
│   │   ├── nike_spider.py
│   │   ├── hm_spider.py
│   │   ├── adidas_spider.py
│   │   └── asos_spider.py
│   ├── pipelines/
│   │   ├── cleaner.py                 # Data normalizer
│   │   └── mongo_writer.py            # DB writer
│   ├── middlewares/
│   │   └── rotating_proxy.py
│   ├── scheduler.py                   # APScheduler for cron jobs
│   ├── scrapy.cfg
│   └── requirements.txt
│
├── docker/
│   ├── docker-compose.yml
│   ├── docker-compose.prod.yml
│   └── nginx/nginx.conf
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
└── README.md
```
