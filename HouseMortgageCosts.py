import streamlit as st
import pandas as pd
import numpy as np
import altair as alt

def calculate_stamp_duty(price):
    """Calculates standard UK (England & NI) Stamp Duty Land Tax (SDLT) for a primary residence."""
    duty = 0.0
    if price > 1500000:
        duty += (price - 1500000) * 0.12
        price = 1500000
    if price > 925000:
        duty += (price - 925000) * 0.10
        price = 925000
    if price > 250000:
        duty += (price - 250000) * 0.05
        price = 250000
    if price > 125000:
        duty += (price - 125000) * 0.02
    return duty

def get_max_mortgage(monthly_payment, annual_rate, years):
    """Calculates the max loan principal based on a monthly payment."""
    if annual_rate == 0:
        return monthly_payment * years * 12
        
    monthly_rate = (annual_rate / 100) / 12
    total_months = years * 12
    
    principal = monthly_payment * (1 - (1 + monthly_rate)**-total_months) / monthly_rate
    return principal

def calculate_monthly_payment(principal, annual_rate, years):
    """Calculates the monthly payment for a given principal and interest rate."""
    if annual_rate == 0:
        return principal / (years * 12)
    
    monthly_rate = (annual_rate / 100) / 12
    total_months = years * 12
    
    payment = principal * (monthly_rate / (1 - (1 + monthly_rate)**-total_months))
    return payment

def find_max_property_price(total_budget):
    """Uses binary search to find the max house price accounting for stamp duty."""
    low = 0.0
    high = total_budget
    
    for _ in range(50):
        mid = (low + high) / 2
        total_cost = mid + calculate_stamp_duty(mid)
        
        if total_cost > total_budget:
            high = mid
        else:
            low = mid
            
    return low


# --- Streamlit App Setup ---

st.set_page_config(page_title="Affordability Calculator", layout="centered")

st.title("🏡 Property Affordability Calculator")
st.markdown("Calculate what value of property you can afford based on your house sale split and new mortgage budget.")

# Disclaimer
st.caption("*Disclaimer: This tool is for educational and illustrative purposes only and does not constitute financial advice. Affordability estimates do not guarantee mortgage approval. Always consult an independent financial advisor or mortgage broker.*")

# --- Session State for Dynamic Form Fields ---
if 'cost_items' not in st.session_state:
    st.session_state.cost_items = [
        {"id": 1, "name": "Buying legal fees", "amount": 2028.0},
        {"id": 2, "name": "Survey", "amount": 500.0},
        {"id": 3, "name": "Searches", "amount": 350.0},
        {"id": 4, "name": "Land Registry", "amount": 171.0},
        {"id": 5, "name": "ID Verification", "amount": 30.0},
        {"id": 6, "name": "Moving costs", "amount": 1500.0},
        {"id": 7, "name": "Furniture & improvements", "amount": 8000.0}
    ]
    st.session_state.next_id = 8

def add_cost():
    """Appends a new empty cost field to the session state."""
    st.session_state.cost_items.append({"id": st.session_state.next_id, "name": "New Cost", "amount": 0.0})
    st.session_state.next_id += 1

def delete_cost(item_id):
    """Removes a cost field based on its unique ID."""
    st.session_state.cost_items = [item for item in st.session_state.cost_items if item["id"] != item_id]


# --- Sidebar Inputs ---

st.sidebar.header("1. Sale of Current House")
sale_price = st.sidebar.number_input("House sale value (£)", value=805000, step=5000)
mortgage_left = st.sidebar.number_input("Outstanding mortgage (£)", value=210000, step=5000)
early_repayment_penalty = st.sidebar.number_input("Early repayment penalty (£)", value=0.0, step=100.0)
selling_legal_fees = st.sidebar.number_input("Selling legal fees (£)", value=2610.0, step=100.0)

ea_fee_type = st.sidebar.radio("Estate Agent Fee Type", ["Fixed Cost", "Percentage + VAT"], index=1)

if ea_fee_type == "Percentage + VAT":
    ea_pct = st.sidebar.number_input("Estate Agent Fee (%)", value=1.0, step=0.1)
    estate_agent = sale_price * (ea_pct / 100) * 1.20 
    st.sidebar.caption(f"**Calculated Fee (inc 20% VAT):** £{estate_agent:,.2f}")
else:
    estate_agent = st.sidebar.number_input("Estate agent fee (£)", value=10440.0, step=100.0)


st.sidebar.header("2. Costs for New House")

# Create headers for the form fields
col_h1, col_h2, col_h3 = st.sidebar.columns([5, 4, 2])
col_h1.caption("**Cost Name**")
col_h2.caption("**Amount (£)**")

fixed_buying_costs = 0.0

# Render dynamic form fields
for i, item in enumerate(st.session_state.cost_items):
    col1, col2, col3 = st.sidebar.columns([5, 4, 2])
    
    new_name = col1.text_input(
        "Name", 
        value=item["name"], 
        key=f"name_{item['id']}", 
        label_visibility="collapsed"
    )
    
    new_amount = col2.number_input(
        "Amount", 
        value=float(item["amount"]), 
        step=100.0, 
        key=f"amount_{item['id']}", 
        label_visibility="collapsed"
    )
    
    st.session_state.cost_items[i]["name"] = new_name
    st.session_state.cost_items[i]["amount"] = new_amount
    fixed_buying_costs += new_amount
    
    if col3.button("❌", key=f"del_{item['id']}", help="Delete this cost"):
        delete_cost(item["id"])
        st.rerun()

st.sidebar.button("+ Add New Cost", on_click=add_cost)

# --- Mid-point Calculations for Available Cash ---
total_profit = sale_price - mortgage_left - early_repayment_penalty - estate_agent - selling_legal_fees
your_share = total_profit / 2
available_cash_for_deposit = your_share - fixed_buying_costs


st.sidebar.markdown("---")
st.sidebar.header("3. New Mortgage Details")

# --- Deposit State Management ---
if 'deposit_overridden' not in st.session_state:
    st.session_state.deposit_overridden = False
if 'prev_available_cash' not in st.session_state:
    st.session_state.prev_available_cash = available_cash_for_deposit

# If upstream sale values changed, force reset the deposit override
if st.session_state.prev_available_cash != available_cash_for_deposit:
    st.session_state.deposit_overridden = False
    st.session_state.user_deposit = float(available_cash_for_deposit)
    st.session_state.prev_available_cash = available_cash_for_deposit

# If user hasn't manually changed the deposit, keep it synced with available cash
if not st.session_state.deposit_overridden:
    st.session_state.user_deposit = float(available_cash_for_deposit)

def reset_deposit():
    st.session_state.deposit_overridden = False
    st.session_state.user_deposit = float(available_cash_for_deposit)

def deposit_changed():
    st.session_state.deposit_overridden = True

col_dep_lbl, col_dep_btn = st.sidebar.columns([3, 2])
with col_dep_lbl:
    st.markdown("**Deposit (£)**")
with col_dep_btn:
    if st.session_state.deposit_overridden:
        st.button("🔄 Reset", on_click=reset_deposit, help="Reset to Cash Available for Deposit")

actual_deposit = st.sidebar.number_input(
    "Deposit (£)", 
    value=st.session_state.get('user_deposit', float(available_cash_for_deposit)), 
    step=1000.0,
    key="user_deposit",
    on_change=deposit_changed,
    label_visibility="collapsed"
)

target_monthly_payment = st.sidebar.number_input("What monthly payment can you afford? (£)", value=1000, step=50)
mortgage_years = st.sidebar.number_input("Length of mortgage (years)", value=12, step=1)
interest_rate = st.sidebar.number_input("Interest rate (%)", value=5.0, step=0.1)


# --- Final Calculations ---
max_mortgage = get_max_mortgage(target_monthly_payment, interest_rate, mortgage_years)
total_buying_power = actual_deposit + max_mortgage
max_property_price = find_max_property_price(total_buying_power)
estimated_stamp_duty = calculate_stamp_duty(max_property_price)


# --- Display Results ---
st.header("Results")

st.subheader("💰 Your Cash from Sale")
col1, col2, col3 = st.columns(3)
col1.metric("Total Profit", f"£{total_profit:,.2f}")
col2.metric("Your Share (50%)", f"£{your_share:,.2f}")
col3.metric("Cash Available for Deposit", f"£{available_cash_for_deposit:,.2f}", help="Your share minus your defined new house fees")

st.subheader("🏦 Your New Mortgage")
col4, col5, col6 = st.columns(3)
col4.metric("Deposit", f"£{actual_deposit:,.2f}")
col5.metric("Target Monthly Payment", f"£{target_monthly_payment:,.2f}")
col6.metric("Max Mortgage Loan", f"£{max_mortgage:,.2f}")

st.markdown("---")
st.subheader("🏠 What can you afford?")

st.success(f"
