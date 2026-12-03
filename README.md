# 🛍️ SHOPI. — Curated E-Commerce Platform

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.x-092E20?style=for-the-badge&logo=django&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-Database-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

A sleek, dark-mode e-commerce web application built with **Django** and **MySQL**, featuring a high-contrast obsidian (`#0d1015`) and amber (`#fbbf24`) aesthetic, dynamic cart and wishlist badge state management, curated hardware/accessory catalogs, and an interactive customer account dashboard.

![Shopi Full Storefront](screenshots/home-full.png)

---

## ✨ Key Features

- **Dark Obsidian & Amber Storefront:** Modern dark UI with custom hero branding, categorized product grids (*Premium Series* & *Core Essentials*), and responsive layout architecture.
- **Dynamic Header & Badge Counters:** Real-time cart and wishlist badge indicators that automatically hide when counts reach zero (`0`) and isolate state cleanly across user sessions.
- **Product Specification Views:** Dedicated product detail pages featuring multi-angle previews, technical spec tables, quantity steppers, and direct *Add to Cart* / *Buy Now* / *Add to Wishlist* actions.
- **Saved Wishlist & Shopping Bag:** Persistent wishlist management with one-click *Add to Bag* conversion, plus a full shopping cart with dynamic subtotal calculations and free express shipping progress tracking.
- **Interactive Account Dashboard:** Tabbed customer profile featuring a **Lumina Gold VIP Tier** points overview, real-time avatar customization/reset, saved shipping addresses, and a metallic obsidian & gold virtual payment card preview.
- **Authentication & Verification:** Integrated sign-in/sign-up flows backed by unit tests (`HeaderContextCountsIsolationTests`) verifying session isolation.

---

## 📸 Interface Showcase

| Product Specification View | Customer Account Dashboard |
| :---: | :---: |
| ![Product Detail](screenshots/product-detail.png) | ![Account Dashboard](screenshots/account-dashboard.png) |

| Saved Wishlist | Shopping Bag & Order Summary |
| :---: | :---: |
| ![Saved Wishlist](screenshots/wishlist.png) | ![Shopping Bag](screenshots/shopping-cart.png) |

---

## 🛠️ Tech Stack

- **Backend:** Python 3.10+, Django, Custom Context Processors & Middleware
- **Database:** MySQL (`shopi`)
- **Frontend:** HTML5, Custom CSS3 (Obsidian & Amber Design System), Vanilla JavaScript (ES6+)
- **Testing:** Django `TestCase` Suite

---

## 📂 Project Structure

```text
project_3/
├── screenshots/
│   ├── account-dashboard.png
│   ├── home-full.png
│   ├── product-detail.png
│   ├── shopping-cart.png
│   └── wishlist.png
├── shopi/
│   ├── app_1/
│   │   ├── media/
│   │   ├── migrations/
│   │   │   ├── __init__.py
│   │   │   ├── 0001_initial.py
│   │   │   ├── 0002_seed_products_and_migrate_data.py
│   │   │   └── 0003_subscriber.py
│   │   ├── static/
│   │   ├── templates/
│   │   │   ├── product/
│   │   │   ├── account.html
│   │   │   ├── cart.html
│   │   │   ├── header-footer.html
│   │   │   ├── home.html
│   │   │   ├── log_in_or_sign_up.html
│   │   │   ├── T-account.html
│   │   │   ├── test.h-f.html
│   │   │   └── wishlist.html
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── api_views.py
│   │   ├── apps.py
│   │   ├── context_processors.py
│   │   ├── middleware.py
│   │   ├── models.py
│   │   ├── services.py
│   │   ├── tests.py
│   │   ├── urls.py
│   │   └── views.py
│   ├── web_app/
│   │   ├── __init__.py
│   │   ├── asgi.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── manage.py
└── README.md
