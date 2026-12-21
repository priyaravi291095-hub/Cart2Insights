import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
import plotly.express as px

# Page configuration
st.set_page_config(
    page_title="Cart2Insights",
    page_icon="🛒",
    layout="wide"
)



# Custom Dashboard Styling

st.markdown("""
    <style>

    /* Main dashboard spacing */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1400px;
    }

    /* Main dashboard title */
    h1 {
        font-weight: 750;
        letter-spacing: -1px;
        padding-bottom: 0.2rem;
    }

    /* Section headings */
    h2, h3 {
        font-weight: 650;
        margin-top: 0.8rem;
    }

    /* KPI metric cards */
    [data-testid="stMetric"] {
        background-color: var(--secondary-background-color);
        padding: 18px 20px;
        border-radius: 12px;
        border: 1px solid rgba(128, 128, 128, 0.25);
        min-height: 110px;
    }

    [data-testid="stMetricLabel"] {
        font-weight: 600;
    }

    [data-testid="stMetricValue"] {
        font-weight: 700;
    }

    /* Horizontal navigation tabs */
    button[role="tab"] {
        font-weight: 600;
        padding: 12px 16px;
    }

    /* Dropdown labels */
    div[data-testid="stSelectbox"] label {
        font-weight: 600;
    }

    /* Consistent divider spacing */
    hr {
        margin-top: 1.5rem;
        margin-bottom: 1.5rem;
    }

    </style>
""", unsafe_allow_html=True)


# PostgreSQL database connection

@st.cache_resource
def get_database_connection():

    db_config = st.secrets["postgres"]

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=db_config["username"],
        password=db_config["password"],
        host=db_config["host"],
        port=db_config["port"],
        database=db_config["database"]
    )
    engine = create_engine(connection_url)

    return engine


# Test database connection

try:
    engine = get_database_connection()

    with engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

    st.success(
        f"Connected successfully to PostgreSQL database: {database_name}"
    )

except Exception as e:
    st.error(f"Database connection failed:{e}")




# Dashboard Header

st.title("🛒 Cart2Insights")
st.subheader("Decoding E-Commerce Performance")

st.markdown(
    """
    An interactive analytics dashboard built using the Olist Brazilian
    E-Commerce dataset.

    Explore business performance through sales trends, customer behaviour,
    seller and product analysis, delivery efficiency, and customer satisfaction.
    """
)

st.divider()


# Horizontal Dashboard Navigation

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "🏠 Business Overview",
    "💰 Sales Analysis",
    "👥 Customer Analysis",
    "📦 Seller & Product",
    "🚚 Delivery Analysis",
    "⭐ Customer Experience"
])




# Business Overview

with tab1:
    st.header("Business Overview")
    st.write(
        "A high-level snapshot of the Olist e-commerce business."
    )

    try:
        # Fetch key business metrics from PostgreSQL
        with engine.connect() as connection:

            total_orders = connection.execute(
                text("SELECT COUNT(*) FROM olist_orders_dataset")
            ).scalar_one()

            customer_records = connection.execute(
                text("SELECT COUNT(*) FROM olist_customers_dataset")
            ).scalar_one()

            unique_customers = connection.execute(
                text("""
                    SELECT COUNT(DISTINCT customer_unique_id)
                    FROM olist_customers_dataset
                """)
            ).scalar_one()

            total_sellers = connection.execute(
                text("SELECT COUNT(*) FROM olist_sellers_dataset")
            ).scalar_one()

            total_products = connection.execute(
                text("SELECT COUNT(*) FROM olist_products_dataset")
            ).scalar_one()

        # Display key business metrics
        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Total Orders", f"{total_orders:,}")
        col2.metric("Unique Customers", f"{unique_customers:,}")
        col3.metric("Customer Records", f"{customer_records:,}")
        col4.metric("Total Sellers", f"{total_sellers:,}")
        col5.metric("Total Products", f"{total_products:,}")

    except Exception as e:
        st.error(f"Unable to load business overview: {e}")

    st.divider()

    st.subheader("About This Dashboard")

    st.write(
        """
        Cart2Insights explores e-commerce performance through six key areas:

        - **Business Overview:** Overall business metrics.
        - **Sales Analysis:** Monthly sales trends and payment performance.
        - **Customer Analysis:** Customer types and spending behaviour.
        - **Seller & Product:** Seller performance and product category sales.
        - **Delivery Analysis:** Delivery timelines and delivery performance.
        - **Customer Experience:** Review scores and customer satisfaction.

        Use the analysis tabs above to explore business patterns and discover
        meaningful insights from the Olist e-commerce dataset.
        """
    )


with tab2:
    st.header("Sales Analysis")

    sales_option = st.selectbox(
        "Select an Analysis",
        [
            "Monthly Total Order Value",
            "Total Payment Value by Payment Method"
        ]
    )

    try:
        with engine.connect() as connection:

            if sales_option == "Monthly Total Order Value":

                monthly_sales_query = """
                    WITH order_values AS (
                        SELECT
                            order_id,
                            SUM(price + freight_value) AS total_order_value
                        FROM olist_order_items_dataset
                        GROUP BY order_id
                    )
                    SELECT
                        DATE_TRUNC(
                            'month',
                            o.order_purchase_timestamp
                        ) AS month,
                        SUM(ov.total_order_value) AS total_order_value
                    FROM olist_orders_dataset o
                    JOIN order_values ov
                        ON o.order_id = ov.order_id
                    WHERE o.order_purchase_timestamp IS NOT NULL
                      AND o.order_purchase_timestamp < DATE '2018-09-01'
                    GROUP BY DATE_TRUNC(
                        'month',
                        o.order_purchase_timestamp
                    )
                    ORDER BY month;
                """

                monthly_sales = pd.read_sql_query(
                    text(monthly_sales_query),
                    connection
                )

                monthly_sales["month"] = pd.to_datetime(
                    monthly_sales["month"]
                )

                st.subheader("Monthly Total Order Value")

                fig = px.line(
                    monthly_sales,
                    x="month",
                    y="total_order_value",
                    markers=True,
                    labels={
                        "month": "Month",
                        "total_order_value": "Total Order Value"
                    }
                )

                fig.update_layout(
                    template="plotly_white",
                    height=420,
                    margin=dict(l=20, r=20, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=13),
                    xaxis=dict(
                        tickformat="%b %Y",
                        dtick="M1",
                        tickangle=-45,
                        title="Month",
                        showgrid=False
                    ),
                    yaxis=dict(
                        title="Total Order Value",
                        showgrid=True,
                        gridcolor="rgba(128,128,128,0.15)"
                    ),
                    hovermode="x unified"
                )

                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(showgrid=True, gridcolor="rgba(128,128,128,0.15)")

                st.plotly_chart(fig, use_container_width=True)

            elif sales_option == "Total Payment Value by Payment Method":

                payment_query = """
                    SELECT
                        payment_type,
                        SUM(payment_value) AS total_payment_value
                    FROM olist_order_payments_dataset
                    GROUP BY payment_type
                    ORDER BY total_payment_value DESC;
                """

                payment_summary = pd.read_sql_query(
                    text(payment_query),
                    connection
                )

                payment_summary["total_payment_value"] = (
                    payment_summary["total_payment_value"].round(2)
                )

                st.subheader("Total Payment Value by Payment Method")

                fig = px.bar(
                    payment_summary,
                    x="payment_type",
                    y="total_payment_value",
                    text="total_payment_value",
                    labels={
                        "payment_type": "Payment Method",
                        "total_payment_value": "Total Payment Value"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:,.2f}",
                    textposition="outside"
                )

                fig.update_layout(
                    template="plotly_white",
                    height=420,
                    margin=dict(l=20, r=20, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=13),
                    xaxis_title="Payment Method",
                    yaxis_title="Total Payment Value",
                    hovermode="closest"
                )

                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(showgrid=True, gridcolor="rgba(128,128,128,0.15)")

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

    except Exception as e:
        st.error(f"Unable to load Sales Analysis: {e}")




with tab3:
    st.header("Customer Analysis")

    customer_option = st.selectbox(
        "Select an Analysis",
        [
            "Customer Type Distribution",
            "Customer Spending Summary",
            "Top 10 Customers by Spending"
        ]
    )

    try:
        with engine.connect() as connection:

            customer_spending_query = """
                WITH order_values AS (
                    SELECT
                        order_id,
                        SUM(price + freight_value) AS total_order_value
                    FROM olist_order_items_dataset
                    GROUP BY order_id
                )
                SELECT
                    c.customer_unique_id,
                    COUNT(DISTINCT o.order_id) AS order_count,
                    SUM(ov.total_order_value) AS total_spending
                FROM olist_customers_dataset c
                JOIN olist_orders_dataset o
                    ON c.customer_id = o.customer_id
                JOIN order_values ov
                    ON o.order_id = ov.order_id
                WHERE o.order_status = 'delivered'
                GROUP BY c.customer_unique_id;
            """

            customer_spending = pd.read_sql_query(
                text(customer_spending_query),
                connection
            )

        # Identify customer types

        customer_spending["customer_type"] = customer_spending[
            "order_count"
        ].apply(
            lambda x: "Repeat Customer" if x > 1
            else "One-Time Customer"
        )

        # 1. Customer Type Distribution

        if customer_option == "Customer Type Distribution":

            customer_type_summary = (
                customer_spending["customer_type"]
                .value_counts()
                .rename_axis("customer_type")
                .reset_index(name="customer_count")
            )

            st.subheader("Customer Type Distribution")

            fig = px.pie(
                customer_type_summary,
                names="customer_type",
                values="customer_count",
                hole=0.4,
                color="customer_type",
                color_discrete_map={
                    "One-Time Customer": "#636EFA",
                    "Repeat Customer": "#00CC96"
                }
            )

            fig.update_traces(
                textinfo="percent+label",
                textposition="inside",
                hovertemplate=(
                    "%{label}<br>"
                    "Customers: %{value:,}<br>"
                    "Percentage: %{percent}<extra></extra>"
                )
            )

            fig.update_layout(
                template="plotly_white",
                height=420,
                margin=dict(l=20, r=20, t=50, b=20),
                title_font_size=18,
                font=dict(size=13),
                showlegend=True
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        # 2. Customer Spending Summary

        elif customer_option == "Customer Spending Summary":

            average_spending = customer_spending[
                "total_spending"
            ].mean()

            maximum_spending = customer_spending[
                "total_spending"
            ].max()

            total_customers = len(customer_spending)

            st.subheader("Customer Spending Summary")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Average Spending per Customer",
                f"{average_spending:,.2f}"
            )

            col2.metric(
                "Maximum Customer Spending",
                f"{maximum_spending:,.2f}"
            )

            col3.metric(
                "Total Customers",
                f"{total_customers:,}"
            )

        # 3. Top 10 Customers by Spending

        elif customer_option == "Top 10 Customers by Spending":

            top_customers = customer_spending.nlargest(
                10, "total_spending"
            ).copy()

            top_customers["total_spending"] = (
                top_customers["total_spending"].round(2)
            )

            st.subheader("Top 10 Customers by Spending")

            fig = px.bar(
                top_customers.sort_values("total_spending"),
                x="total_spending",
                y="customer_unique_id",
                orientation="h",
                text="total_spending",
                labels={
                    "customer_unique_id": "Customer ID",
                    "total_spending": "Total Spending"
                }
            )

            fig.update_traces(
                texttemplate="%{text:,.2f}",
                textposition="outside",
                cliponaxis=False
            )

            fig.update_layout(
                template="plotly_white",
                height=480,
                margin=dict(l=20, r=40, t=50, b=20),
                title_font_size=18,
                font=dict(size=12),
                xaxis_title="Total Spending",
                yaxis_title="Customer ID",
                hovermode="closest"
            )

            fig.update_xaxes(showgrid=True, gridcolor="rgba(128,128,128,0.15)")
            fig.update_yaxes(showgrid=False)

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.dataframe(
                top_customers[
                    [
                        "customer_unique_id",
                        "order_count",
                        "total_spending"
                    ]
                ],
                hide_index=True,
                use_container_width=True
            )

    except Exception as e:
        st.error(f"Unable to load Customer Analysis: {e}")



with tab4:
    st.header("Seller & Product Analysis")

    seller_product_option = st.selectbox(
        "Select an Analysis",
        [
            "Top 10 Sellers by Sales Value",
            "Top 10 Sellers by Order Count",
            "Top 10 Product Categories by Sales Value"
        ]
    )

    try:
        with engine.connect() as connection:

            # 1. Top 10 Sellers by Sales Value

            if seller_product_option == "Top 10 Sellers by Sales Value":

                seller_sales_query = """
                    SELECT
                        oi.seller_id,
                        SUM(oi.price) AS seller_sales_value,
                        COUNT(DISTINCT oi.order_id) AS seller_order_count
                    FROM olist_order_items_dataset oi
                    JOIN olist_orders_dataset o
                        ON oi.order_id = o.order_id
                    
                    GROUP BY oi.seller_id
                    ORDER BY seller_sales_value DESC
                    LIMIT 10;
                """

                seller_sales = pd.read_sql_query(
                    text(seller_sales_query),
                    connection
                )

                seller_sales["seller_sales_value"] = (
                    seller_sales["seller_sales_value"].round(2)
                )

                st.subheader("Top 10 Sellers by Sales Value")

                fig = px.bar(
                    seller_sales.sort_values("seller_sales_value"),
                    x="seller_sales_value",
                    y="seller_id",
                    orientation="h",
                    text="seller_sales_value",
                    labels={
                        "seller_id": "Seller ID",
                        "seller_sales_value": "Product Sales Value"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:,.2f}",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Seller ID: %{y}<br>"
                        "Product Sales Value: %{x:,.2f}"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=520,
                    margin=dict(l=20, r=40, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=11),
                    xaxis_title="Product Sales Value",
                    yaxis_title="Seller ID",
                    hovermode="closest"
                )

                fig.update_xaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )
                fig.update_yaxes(showgrid=False)

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    seller_sales,
                    hide_index=True,
                    use_container_width=True
                )

            # 2. Top 10 Sellers by Order Count

            elif seller_product_option == "Top 10 Sellers by Order Count":

                seller_orders_query = """
                    SELECT
                        oi.seller_id,
                        COUNT(DISTINCT oi.order_id) AS seller_order_count,
                        SUM(oi.price) AS seller_sales_value
                    FROM olist_order_items_dataset oi
                    JOIN olist_orders_dataset o
                        ON oi.order_id = o.order_id
                    
                    GROUP BY oi.seller_id
                    ORDER BY seller_order_count DESC
                    LIMIT 10;
                """

                seller_orders = pd.read_sql_query(
                    text(seller_orders_query),
                    connection
                )

                seller_orders["seller_sales_value"] = (
                    seller_orders["seller_sales_value"].round(2)
                )

                st.subheader("Top 10 Sellers by Order Count")

                fig = px.bar(
                    seller_orders.sort_values("seller_order_count"),
                    x="seller_order_count",
                    y="seller_id",
                    orientation="h",
                    text="seller_order_count",
                    labels={
                        "seller_id": "Seller ID",
                        "seller_order_count": "Number of Orders"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:,}",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Seller ID: %{y}<br>"
                        "Number of Orders: %{x:,}"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=520,
                    margin=dict(l=20, r=40, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=11),
                    xaxis_title="Number of Orders",
                    yaxis_title="Seller ID",
                    hovermode="closest"
                )

                fig.update_xaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )
                fig.update_yaxes(showgrid=False)

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    seller_orders,
                    hide_index=True,
                    use_container_width=True
                )

            # 3. Top 10 Product Categories by Sales Value

            elif seller_product_option == "Top 10 Product Categories by Sales Value":

                category_sales_query = """
                    SELECT
                        COALESCE(
                            t.product_category_name_english,
                            p.product_category_name,
                            'Unknown'
                        ) AS product_category,
                        SUM(oi.price) AS product_sales_value
                    FROM olist_order_items_dataset oi
                    JOIN olist_orders_dataset o
                        ON oi.order_id = o.order_id
                    JOIN olist_products_dataset p
                        ON oi.product_id = p.product_id
                    LEFT JOIN product_category_name_translation t
                        ON p.product_category_name =
                           t.product_category_name
                    
                    GROUP BY product_category
                    ORDER BY product_sales_value DESC
                    LIMIT 10;
                """

                category_sales = pd.read_sql_query(
                    text(category_sales_query),
                    connection
                )

                
                category_sales["product_sales_value"] = (
                    category_sales["product_sales_value"].round(2)
                )

                st.subheader("Top 10 Product Categories by Sales Value")

                fig = px.bar(
                    category_sales.sort_values("product_sales_value"),
                    x="product_sales_value",
                    y="product_category",
                    orientation="h",
                    text="product_sales_value",
                    labels={
                        "product_category": "Product Category",
                        "product_sales_value": "Product Sales Value"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:,.2f}",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Category: %{y}<br>"
                        "Product Sales Value: %{x:,.2f}"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=520,
                    margin=dict(l=20, r=40, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=12),
                    xaxis_title="Product Sales Value",
                    yaxis_title="Product Category",
                    hovermode="closest"
                )

                fig.update_xaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )
                fig.update_yaxes(showgrid=False)

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    category_sales,
                    hide_index=True,
                    use_container_width=True
                )

    except Exception as e:
        st.error(f"Unable to load Seller & Product Analysis: {e}")




with tab5:
    st.header("Delivery Analysis")

    delivery_option = st.selectbox(
        "Select Delivery Analysis",
        [
            "Delivery Status Distribution",
            "Average Delivery Time",
            "Delivery Status vs Customer Review Score"
        ]
    )

    try:

        with engine.connect() as connection:

            # --------------------------------------------------
            # 1. DELIVERY STATUS DISTRIBUTION
            # --------------------------------------------------

            if delivery_option == "Delivery Status Distribution":

                delivery_query = """
                    SELECT
                        CASE
                            WHEN order_delivered_customer_date IS NULL
                              OR order_estimated_delivery_date IS NULL
                                THEN 'Not Delivered / Unknown'

                            WHEN DATE(order_delivered_customer_date)
                                 < DATE(order_estimated_delivery_date)
                                THEN 'Early'

                            WHEN DATE(order_delivered_customer_date)
                                 > DATE(order_estimated_delivery_date)
                                THEN 'Late'

                            ELSE 'On Time'
                        END AS delivery_status,

                        COUNT(*) AS order_count

                    FROM olist_orders_dataset

                    GROUP BY delivery_status;
                """

                delivery_data = pd.read_sql_query(
                    text(delivery_query),
                    connection
                )

                total_orders = delivery_data["order_count"].sum()

                delivery_data["percentage"] = (
                    delivery_data["order_count"] / total_orders * 100
                ).round(2)

                st.subheader("Delivery Status Distribution")

                fig = px.bar(
                    delivery_data,
                    x="delivery_status",
                    y="order_count",
                    color="delivery_status",
                    text="percentage",
                    labels={
                        "delivery_status": "Delivery Status",
                        "order_count": "Number of Orders"
                    },
                    color_discrete_map={
                        "Early": "#00CC96",
                        "On Time": "#636EFA",
                        "Late": "#EF553B",
                        "Not Delivered / Unknown": "#AB63FA"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:.2f}%",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Delivery Status: %{x}<br>"
                        "Number of Orders: %{y:,}<br>"
                        "Percentage: %{text:.2f}%"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=420,
                    margin=dict(l=20, r=30, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=13),
                    xaxis_title="Delivery Status",
                    yaxis_title="Number of Orders",
                    showlegend=False,
                    hovermode="closest"
                )

                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    delivery_data,
                    hide_index=True,
                    use_container_width=True
                )

            # --------------------------------------------------
            # 2. AVERAGE DELIVERY TIME
            # --------------------------------------------------

            elif delivery_option == "Average Delivery Time":

                delivery_time_query = """
                    SELECT
                        AVG(
                            EXTRACT(
                                EPOCH FROM (
                                    order_delivered_customer_date
                                    - order_purchase_timestamp
                                )
                            ) / 86400.0
                        ) AS average_delivery_days,

                        PERCENTILE_CONT(0.5) WITHIN GROUP (
                            ORDER BY EXTRACT(
                                EPOCH FROM (
                                    order_delivered_customer_date
                                    - order_purchase_timestamp
                                )
                            ) / 86400.0
                        ) AS median_delivery_days

                    FROM olist_orders_dataset

                    WHERE order_delivered_customer_date IS NOT NULL;
                """

                delivery_time = pd.read_sql_query(
                    text(delivery_time_query),
                    connection
                )

                avg_days = delivery_time.loc[
                    0, "average_delivery_days"
                ]

                median_days = delivery_time.loc[
                    0, "median_delivery_days"
                ]

                st.subheader("Average Delivery Time")

                col1, col2 = st.columns(2)

                col1.metric(
                    "Average Delivery Days",
                    f"{avg_days:.2f} days"
                )

                col2.metric(
                    "Median Delivery Days",
                    f"{median_days:.2f} days"
                )

                st.caption(
                    "Delivery time is calculated from the purchase date "
                    "to the actual customer delivery date. "
                    "Only delivered orders are included."
                )

            # --------------------------------------------------
            # 3. DELIVERY STATUS VS CUSTOMER REVIEW SCORE
            # --------------------------------------------------

            elif delivery_option == "Delivery Status vs Customer Review Score":

                review_query = """
                    WITH delivery_status AS (

                        SELECT
                            order_id,

                            CASE
                                WHEN order_delivered_customer_date IS NULL
                                  OR order_estimated_delivery_date IS NULL
                                    THEN 'Not Delivered / Unknown'

                                WHEN DATE(order_delivered_customer_date)
                                     < DATE(order_estimated_delivery_date)
                                    THEN 'Early'

                                WHEN DATE(order_delivered_customer_date)
                                     > DATE(order_estimated_delivery_date)
                                    THEN 'Late'

                                ELSE 'On Time'
                            END AS delivery_status

                        FROM olist_orders_dataset
                    ),

                    review_summary AS (

                        SELECT
                            order_id,
                            AVG(review_score) AS average_review_score

                        FROM olist_order_reviews_dataset

                        GROUP BY order_id
                    )

                    SELECT
                        d.delivery_status,

                        ROUND(
                            AVG(r.average_review_score)::numeric,
                            2
                        ) AS average_review_score,

                        COUNT(*) AS review_count

                    FROM delivery_status d

                    INNER JOIN review_summary r
                        ON d.order_id = r.order_id

                    GROUP BY d.delivery_status

                    ORDER BY
                        CASE d.delivery_status
                            WHEN 'Early' THEN 1
                            WHEN 'On Time' THEN 2
                            WHEN 'Late' THEN 3
                            ELSE 4
                        END;
                """

                review_data = pd.read_sql_query(
                    text(review_query),
                    connection
                )

                st.subheader(
                    "Delivery Status vs Customer Review Score"
                )

                fig = px.bar(
                    review_data,
                    x="delivery_status",
                    y="average_review_score",
                    color="delivery_status",
                    text="average_review_score",
                    labels={
                        "delivery_status": "Delivery Status",
                        "average_review_score": "Average Review Score"
                    },
                    color_discrete_map={
                        "Early": "#00CC96",
                        "On Time": "#636EFA",
                        "Late": "#EF553B",
                        "Not Delivered / Unknown": "#AB63FA"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:.2f}",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Delivery Status: %{x}<br>"
                        "Average Review Score: %{y:.2f}<br>"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=420,
                    margin=dict(l=20, r=30, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=13),
                    xaxis_title="Delivery Status",
                    yaxis_title="Average Review Score",
                    yaxis_range=[0, 5.5],
                    showlegend=False,
                    hovermode="closest"
                )

                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    review_data,
                    hide_index=True,
                    use_container_width=True
                )

    except Exception as e:

        st.error(f"Unable to load Delivery Analysis: {e}")



with tab6:

    st.header("Customer Experience")

    experience_option = st.selectbox(
        "Select Customer Experience Analysis",
        [
            "Review Score Distribution",
            "Average Review Score",
            "Review Score by Payment Method"
        ]
    )

    try:

        with engine.connect() as connection:

            # --------------------------------------------------
            # 1. REVIEW SCORE DISTRIBUTION
            # --------------------------------------------------

            if experience_option == "Review Score Distribution":

                review_distribution_query = """
                    SELECT
                        review_score,
                        COUNT(*) AS review_count

                    FROM olist_order_reviews_dataset

                    WHERE review_score IS NOT NULL

                    GROUP BY review_score

                    ORDER BY review_score;
                """

                review_data = pd.read_sql_query(
                    text(review_distribution_query),
                    connection
                )

                total_reviews = review_data["review_count"].sum()

                review_data["percentage"] = (
                    review_data["review_count"] / total_reviews * 100
                ).round(2)

                st.subheader("Customer Review Score Distribution")

                fig = px.bar(
                    review_data,
                    x="review_score",
                    y="review_count",
                    text="percentage",
                    color="review_score",
                    labels={
                        "review_score": "Review Score",
                        "review_count": "Number of Reviews"
                    },
                    color_continuous_scale="Blues"
                )

                fig.update_traces(
                    texttemplate="%{text:.2f}%",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Review Score: %{x}<br>"
                        "Number of Reviews: %{y:,}<br>"
                        "Percentage: %{text:.2f}%"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=420,
                    margin=dict(l=20, r=30, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=13),
                    xaxis_title="Review Score",
                    yaxis_title="Number of Reviews",
                    xaxis=dict(
                        tickmode="linear",
                        tick0=1,
                        dtick=1
                    ),
                    coloraxis_showscale=False,
                    hovermode="closest"
                )

                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    review_data,
                    hide_index=True,
                    use_container_width=True
                )

            # --------------------------------------------------
            # 2. AVERAGE REVIEW SCORE
            # --------------------------------------------------

            elif experience_option == "Average Review Score":

                average_review_query = """
                    SELECT
                        COUNT(*) AS total_reviews,
                        ROUND(AVG(review_score)::numeric, 2)
                            AS average_review_score,
                        MODE() WITHIN GROUP (
                            ORDER BY review_score
                        ) AS most_common_review_score

                    FROM olist_order_reviews_dataset

                    WHERE review_score IS NOT NULL;
                """

                average_review = pd.read_sql_query(
                    text(average_review_query),
                    connection
                )

                st.subheader("Overall Customer Review Summary")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Total Reviews",
                    f"{average_review.loc[0, 'total_reviews']:,}"
                )

                col2.metric(
                    "Average Review Score",
                    f"{average_review.loc[0, 'average_review_score']:.2f} / 5"
                )

                col3.metric(
                    "Most Common Score",
                    average_review.loc[0, "most_common_review_score"]
                )

                st.caption(
                    "The average review score represents the overall "
                    "customer rating across available reviews."
                )

            # --------------------------------------------------
            # 3. REVIEW SCORE BY PAYMENT METHOD
            # --------------------------------------------------

            elif experience_option == "Review Score by Payment Method":

                payment_review_query = """
                    WITH order_payment AS (

                        SELECT
                            order_id,
                            CASE
                                WHEN COUNT(DISTINCT payment_type) > 1
                                    THEN 'Multiple'
                                ELSE MAX(payment_type)
                            END AS payment_method

                        FROM olist_order_payments_dataset

                        GROUP BY order_id
                    ),

                    order_review AS (

                        SELECT
                            order_id,
                            AVG(review_score) AS average_review_score

                        FROM olist_order_reviews_dataset

                        WHERE review_score IS NOT NULL

                        GROUP BY order_id
                    )

                    SELECT
                        p.payment_method,

                        ROUND(
                            AVG(r.average_review_score)::numeric,
                            2
                        ) AS average_review_score,

                        COUNT(*) AS order_count

                    FROM order_payment p

                    INNER JOIN order_review r
                        ON p.order_id = r.order_id

                    WHERE p.payment_method IS NOT NULL

                    GROUP BY p.payment_method

                    ORDER BY average_review_score DESC;
                """

                payment_review_data = pd.read_sql_query(
                    text(payment_review_query),
                    connection
                )

                st.subheader("Customer Review Score by Payment Method")

                fig = px.bar(
                    payment_review_data,
                    x="payment_method",
                    y="average_review_score",
                    color="payment_method",
                    text="average_review_score",
                    labels={
                        "payment_method": "Payment Method",
                        "average_review_score": "Average Review Score"
                    }
                )

                fig.update_traces(
                    texttemplate="%{text:.2f}",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate=(
                        "Payment Method: %{x}<br>"
                        "Average Review Score: %{y:.2f}"
                        "<extra></extra>"
                    )
                )

                fig.update_layout(
                    template="plotly_white",
                    height=420,
                    margin=dict(l=20, r=30, t=50, b=20),
                    title_font_size=18,
                    font=dict(size=13),
                    xaxis_title="Payment Method",
                    yaxis_title="Average Review Score",
                    yaxis_range=[0, 5.5],
                    showlegend=False,
                    hovermode="closest"
                )

                fig.update_xaxes(showgrid=False)
                fig.update_yaxes(
                    showgrid=True,
                    gridcolor="rgba(128,128,128,0.15)"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    payment_review_data,
                    hide_index=True,
                    use_container_width=True
                )

    except Exception as e:

        st.error(f"Unable to load Customer Experience: {e}")
