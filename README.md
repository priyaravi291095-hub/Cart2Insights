# Cart2Insights – Decoding E-Commerce Performance

## Project Overview
Cart2Insights is an end-to-end e-commerce data analytics project using the Brazilian Olist E-Commerce dataset. It explores sales, customers, sellers, products, delivery performance, and customer experience.

## Tools & Technologies
- Python
- Pandas
- PostgreSQL
- SQLAlchemy
- Streamlit
- Plotly
- Jupyter Notebook

## Project Structure
- `Raw_Data/` – Original datasets
- `Cleaned_Data/` – Cleaned and feature-engineered datasets
- `Notebooks/` – SQL analysis, feature engineering, EDA and statistical analysis
- `app.py` – Interactive Streamlit dashboard
- `requirements.txt` – Python dependencies

## Dashboard Sections
1. Business Overview
2. Sales Analysis
3. Customer Analysis
4. Seller & Product Analysis
5. Delivery Analysis
6. Customer Experience

## How to Run
1. Install the required libraries:
   `pip install -r requirements.txt`
2. Configure your PostgreSQL credentials in `.streamlit/secrets.toml`.
3. Run the dashboard:
   `streamlit run app.py`

## Dataset
Brazilian Olist E-Commerce public dataset.

## Project Status
Completed dashboard development; documentation and GitHub preparation in progress.