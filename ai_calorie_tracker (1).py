"""
AI Calorie Tracker - UPGRADED Full Version
===========================================
Matches full spec from Calorie_Tracker.docx:
- 100+ food database with full macros + micros
- 6-page navigation
- Gender-aware BMR with 5 activity levels
- Nutrient gap analysis (ICMR India RDI)
- Macro distribution goals (Keto, High-Carb, etc.)
- Water tracking
- Diet Assessment page
- Weekly report with stacked macro chart
- Light green/white health theme (Nunito + Poppins)
"""

import streamlit as st
import sqlite3
import hashlib
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import date, timedelta
from PIL import Image

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="AI Calorie Tracker",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CUSTOM CSS  (Fresh lime green + white theme)
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;500;600;700;800&family=Poppins:wght@500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Nunito', sans-serif; }
h1,h2,h3,h4 { font-family: 'Poppins', sans-serif !important; font-weight: 700 !important; color: #14532D !important; }

.stApp { background: #F0FDF4; }

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #14532D 0%, #166534 100%) !important;
    border-right: none;
}
section[data-testid="stSidebar"] * { color: #dcfce7 !important; }

.metric-card {
    background: white; border-radius: 16px; padding: 1.2rem 1.4rem;
    text-align: center; box-shadow: 0 2px 12px rgba(20,83,45,0.08);
    border-left: 4px solid #22C55E; margin-bottom: 0.5rem;
}
.metric-label { color: #6B7280; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.1em; font-family: 'Poppins', sans-serif; }
.metric-value { color: #14532D; font-size: 1.9rem; font-family: 'Poppins', sans-serif; font-weight: 800; line-height: 1.1; }
.metric-unit  { color: #9CA3AF; font-size: 0.75rem; }

.prog-outer { background: #DCFCE7; border-radius: 50px; height: 14px; width: 100%; overflow: hidden; margin-top: 0.4rem; }
.prog-inner  { height: 100%; border-radius: 50px; transition: width 0.5s ease; }

.badge { display:inline-block; padding: 2px 10px; border-radius: 20px; font-size: 0.72rem; font-family:'Poppins'; font-weight:600; }
.badge-veg    { background:#DCFCE7; color:#166534; }
.badge-nonveg { background:#FEE2E2; color:#991B1B; }
.badge-dairy  { background:#EFF6FF; color:#1E40AF; }
.badge-cal    { background:#FEF9C3; color:#854D0E; }

.food-row {
    background: #F9FAFB; border-radius: 10px; padding: 0.75rem 1rem;
    margin-bottom: 0.45rem; border-left: 3px solid #22C55E;
    color: #374151; font-size: 0.88rem;
}

.warn-banner    { background:#FEF2F2; border:1px solid #FECACA; border-radius:12px; padding:1rem 1.4rem; color:#DC2626; margin-bottom:0.8rem; }
.success-banner { background:#F0FDF4; border:1px solid #BBF7D0; border-radius:12px; padding:1rem 1.4rem; color:#166534; margin-bottom:0.8rem; }
.info-banner    { background:#EFF6FF; border:1px solid #BFDBFE; border-radius:12px; padding:1rem 1.4rem; color:#1E40AF; margin-bottom:0.8rem; }
.amber-banner   { background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px; padding:1rem 1.4rem; color:#92400E; margin-bottom:0.8rem; }

.stTextInput input, .stNumberInput input {
    background: white !important; border: 1.5px solid #D1FAE5 !important;
    border-radius: 8px !important; color: #111827 !important;
}
label { color: #374151 !important; font-size: 0.83rem !important; font-family:'Poppins',sans-serif !important; font-weight:600 !important; }

.stButton > button {
    background: linear-gradient(135deg, #22C55E, #16A34A) !important;
    color: white !important; border: none !important; border-radius: 10px !important;
    font-family: 'Poppins', sans-serif !important; font-weight: 700 !important;
    padding: 0.55rem 1.5rem !important; transition: all 0.2s ease !important;
}
.stButton > button:hover { transform: translateY(-1px) !important; box-shadow: 0 4px 16px rgba(34,197,94,0.35) !important; }

.app-logo { font-family:'Poppins',sans-serif; font-weight:800; font-size:1.5rem; color:#22C55E; }
.app-sub  { color:#86EFAC; font-size:0.8rem; margin-top:-0.5rem; }

#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# FOOD DATABASE
# (cal, protein_g, carbs_g, fat_g, fiber_g, sugar_g,
#  sodium_mg, calcium_mg, iron_mg, vitC_mg, vitD_mcg,
#  potassium_mg, cholesterol_mg, category, is_indian)
# All values per 100g
# ─────────────────────────────────────────────
FOOD_DB = {
    # GRAINS & CEREALS
    "white rice":       (130,2.7,28.2,0.3,0.4,0.0,1,10,0.2,0.0,0.0,35,0,"Grains & Cereals",True),
    "brown rice":       (123,2.6,25.6,0.9,1.8,0.0,5,10,0.4,0.0,0.0,79,0,"Grains & Cereals",True),
    "basmati rice":     (121,2.5,25.2,0.4,0.5,0.0,1,8,0.2,0.0,0.0,30,0,"Grains & Cereals",True),
    "wheat chapati":    (297,7.9,52.0,7.0,2.7,0.0,393,30,2.1,0.0,0.0,120,0,"Grains & Cereals",True),
    "paratha":          (260,6.5,36.0,10.0,2.0,0.0,350,25,1.8,0.0,0.0,100,0,"Grains & Cereals",True),
    "puri":             (300,5.5,37.0,14.0,1.5,0.0,280,20,1.5,0.0,0.0,90,0,"Grains & Cereals",True),
    "naan":             (310,9.0,50.0,7.0,1.8,2.0,520,35,2.5,0.0,0.0,110,0,"Grains & Cereals",True),
    "whole wheat bread":(252,9.0,43.0,4.5,7.0,6.0,472,107,2.5,0.0,0.0,248,0,"Grains & Cereals",False),
    "white bread":      (265,9.0,49.0,3.5,2.3,5.0,490,151,2.9,0.0,0.0,115,0,"Grains & Cereals",False),
    "oats":             (389,17.0,66.0,7.0,11.0,1.0,2,54,4.7,0.0,0.0,429,0,"Grains & Cereals",False),
    "pasta":            (220,8.1,43.0,1.3,1.8,0.6,6,7,1.3,0.0,0.0,45,0,"Grains & Cereals",False),
    "noodles":          (138,4.5,25.0,2.0,1.0,0.5,340,8,0.9,0.0,0.0,30,0,"Grains & Cereals",False),
    "idli":             (58,2.0,11.0,0.4,0.5,0.0,120,15,0.4,0.0,0.0,40,0,"Grains & Cereals",True),
    "dosa":             (168,3.8,25.0,5.5,1.2,0.0,210,20,0.8,0.0,0.0,70,0,"Grains & Cereals",True),
    "poha":             (180,4.0,35.0,3.0,1.5,0.5,15,8,1.2,2.0,0.0,90,0,"Grains & Cereals",True),
    "upma":             (150,3.5,25.0,4.0,1.0,0.5,280,12,0.8,3.0,0.0,80,0,"Grains & Cereals",True),
    "cornflakes":       (357,8.0,84.0,0.4,2.0,7.0,1005,1,8.0,0.0,0.0,100,0,"Grains & Cereals",False),
    "quinoa":           (120,4.4,22.0,2.0,2.8,0.0,7,17,1.5,0.0,0.0,172,0,"Grains & Cereals",False),
    # PULSES & LEGUMES
    "dal toor":         (116,9.0,18.0,1.0,5.5,1.0,10,73,1.8,0.0,0.0,350,0,"Pulses & Legumes",True),
    "dal moong":        (105,7.5,16.0,0.8,4.5,1.5,8,50,1.4,4.0,0.0,300,0,"Pulses & Legumes",True),
    "dal masoor":       (116,9.0,18.5,0.5,5.0,1.2,6,56,3.3,1.5,0.0,369,0,"Pulses & Legumes",True),
    "chana dal":        (164,10.0,27.0,2.5,8.0,2.0,18,45,2.5,0.0,0.0,350,0,"Pulses & Legumes",True),
    "rajma":            (127,8.7,22.8,0.5,7.4,0.3,2,50,2.9,1.5,0.0,408,0,"Pulses & Legumes",True),
    "chole chickpeas":  (164,10.0,27.0,2.6,7.6,4.8,24,57,2.9,1.3,0.0,291,0,"Pulses & Legumes",True),
    "black beans":      (132,8.9,23.7,0.5,8.7,0.3,1,27,2.1,0.0,0.0,355,0,"Pulses & Legumes",False),
    "soya chunks":      (345,52.0,33.0,0.5,13.0,0.0,14,350,10.4,0.0,0.0,1800,0,"Pulses & Legumes",True),
    "tofu":             (76,8.1,1.9,4.8,0.3,0.7,7,350,2.7,0.1,0.0,121,0,"Pulses & Legumes",False),
    # VEGETABLES
    "potato":           (77,2.0,17.5,0.1,2.2,0.8,6,12,0.8,19.7,0.0,421,0,"Vegetables",True),
    "sweet potato":     (86,1.6,20.1,0.1,3.0,4.2,55,30,0.6,2.4,0.0,337,0,"Vegetables",True),
    "spinach":          (23,2.9,3.6,0.4,2.2,0.4,79,99,2.7,28.1,0.0,558,0,"Vegetables",True),
    "broccoli":         (34,2.8,7.0,0.4,2.6,1.7,33,47,0.7,89.2,0.0,316,0,"Vegetables",False),
    "carrot":           (41,0.9,9.6,0.2,2.8,4.7,69,33,0.3,5.9,0.0,320,0,"Vegetables",True),
    "tomato":           (18,0.9,3.9,0.2,1.2,2.6,5,10,0.3,13.7,0.0,237,0,"Vegetables",True),
    "cucumber":         (15,0.7,3.6,0.1,0.5,1.7,2,16,0.3,2.8,0.0,147,0,"Vegetables",True),
    "onion":            (40,1.1,9.3,0.1,1.7,4.2,4,23,0.2,7.4,0.0,146,0,"Vegetables",True),
    "cauliflower":      (25,1.9,5.0,0.3,2.0,1.9,30,22,0.4,48.2,0.0,299,0,"Vegetables",True),
    "cabbage":          (25,1.3,5.8,0.1,2.5,3.2,18,40,0.5,36.6,0.0,170,0,"Vegetables",True),
    "capsicum":         (31,1.0,6.0,0.3,2.1,4.2,4,7,0.4,127.7,0.0,175,0,"Vegetables",True),
    "mushroom":         (22,3.1,3.3,0.3,1.0,2.0,5,3,0.5,2.1,0.2,318,0,"Vegetables",False),
    "peas":             (81,5.4,14.5,0.4,5.1,5.7,5,25,1.5,40.0,0.0,244,0,"Vegetables",True),
    "bitter gourd":     (17,1.0,3.7,0.2,2.8,1.6,5,19,0.4,84.0,0.0,296,0,"Vegetables",True),
    "green salad":      (20,1.5,3.5,0.3,1.8,1.5,20,30,0.5,15.0,0.0,200,0,"Vegetables",False),
    # FRUITS
    "apple":            (52,0.3,13.8,0.2,2.4,10.4,1,6,0.1,4.6,0.0,107,0,"Fruits",False),
    "banana":           (89,1.1,22.8,0.3,2.6,12.2,1,5,0.3,8.7,0.0,358,0,"Fruits",False),
    "mango":            (60,0.8,15.0,0.4,1.6,13.7,1,11,0.2,36.4,0.0,168,0,"Fruits",True),
    "orange":           (47,0.9,11.8,0.1,2.4,9.4,0,40,0.1,53.2,0.0,181,0,"Fruits",False),
    "grapes":           (69,0.7,18.1,0.2,0.9,15.5,2,10,0.4,3.2,0.0,191,0,"Fruits",False),
    "watermelon":       (30,0.6,7.6,0.2,0.4,6.2,1,7,0.2,8.1,0.0,112,0,"Fruits",False),
    "strawberry":       (32,0.7,7.7,0.3,2.0,4.9,1,16,0.4,58.8,0.0,153,0,"Fruits",False),
    "papaya":           (43,0.5,11.0,0.3,1.7,7.8,8,20,0.3,60.9,0.0,182,0,"Fruits",True),
    "guava":            (68,2.6,14.3,1.0,5.4,8.9,2,18,0.3,228.3,0.0,417,0,"Fruits",True),
    "pomegranate":      (83,1.7,18.7,1.2,4.0,13.7,3,10,0.3,10.2,0.0,236,0,"Fruits",True),
    "pineapple":        (50,0.5,13.1,0.1,1.4,9.9,1,13,0.3,47.8,0.0,109,0,"Fruits",False),
    # DAIRY
    "whole milk":       (61,3.2,4.8,3.3,0.0,5.0,44,113,0.0,0.5,1.2,143,10,"Dairy",False),
    "toned milk":       (42,3.5,4.8,1.5,0.0,5.0,44,120,0.0,0.8,1.0,152,5,"Dairy",True),
    "curd dahi":        (98,3.5,11.4,4.3,0.0,11.4,364,121,0.1,0.5,0.1,141,14,"Dairy",True),
    "low fat yogurt":   (63,10.0,7.0,0.4,0.0,7.0,70,183,0.1,0.5,0.1,234,5,"Dairy",False),
    "paneer":           (265,18.3,1.2,20.8,0.0,1.2,28,480,0.3,0.0,0.0,150,60,"Dairy",True),
    "cheese cheddar":   (402,25.0,1.3,33.1,0.0,0.5,621,710,0.7,0.0,0.6,98,105,"Dairy",False),
    "butter":           (717,0.9,0.1,81.1,0.0,0.1,11,24,0.0,0.0,1.5,24,215,"Dairy",False),
    "ghee":             (900,0.0,0.0,99.5,0.0,0.0,0,0,0.0,0.0,0.0,0,256,"Dairy",True),
    "whey protein":     (400,80.0,10.0,5.0,0.0,5.0,200,200,1.0,0.0,0.0,300,50,"Dairy",False),
    # MEAT & POULTRY
    "chicken breast":   (165,31.0,0.0,3.6,0.0,0.0,74,15,1.0,0.0,0.1,256,85,"Meat & Poultry",False),
    "chicken curry":    (150,14.0,5.0,8.5,0.5,0.5,420,20,1.2,3.0,0.1,200,65,"Meat & Poultry",True),
    "chicken biryani":  (200,12.0,22.0,7.0,1.0,1.5,480,25,1.5,2.0,0.1,180,55,"Meat & Poultry",True),
    "mutton":           (294,25.6,0.0,21.0,0.0,0.0,72,21,2.3,0.0,0.3,310,97,"Meat & Poultry",True),
    "mutton curry":     (250,20.0,6.0,16.0,0.5,0.5,520,25,2.5,2.0,0.3,280,85,"Meat & Poultry",True),
    "turkey":           (189,29.0,0.0,7.7,0.0,0.0,70,20,1.6,0.0,0.2,298,95,"Meat & Poultry",False),
    # FISH & SEAFOOD
    "rohu fish":        (97,16.6,0.0,3.3,0.0,0.0,62,650,1.0,0.0,2.5,320,55,"Fish & Seafood",True),
    "salmon":           (208,20.0,0.0,13.0,0.0,0.0,59,12,0.8,3.9,11.1,363,63,"Fish & Seafood",False),
    "tuna":             (116,26.0,0.0,1.0,0.0,0.0,50,10,1.3,0.0,5.4,444,45,"Fish & Seafood",False),
    "prawns shrimp":    (99,18.0,0.9,1.7,0.0,0.0,119,70,2.4,1.6,0.0,185,152,"Fish & Seafood",True),
    "sardines":         (208,24.6,0.0,11.5,0.0,0.0,307,382,2.9,0.0,4.8,397,142,"Fish & Seafood",False),
    # EGGS
    "whole egg":        (155,13.0,1.1,10.6,0.0,1.1,124,56,1.8,0.0,2.0,138,373,"Eggs",False),
    "egg white":        (52,11.0,0.7,0.2,0.0,0.7,166,7,0.1,0.0,0.0,163,0,"Eggs",False),
    "boiled egg":       (155,13.0,1.1,10.6,0.0,1.1,124,56,1.8,0.0,2.0,138,373,"Eggs",False),
    # NUTS & SEEDS
    "almonds":          (579,21.0,22.0,50.0,12.5,4.4,1,264,3.7,0.0,0.0,733,0,"Nuts & Seeds",False),
    "walnuts":          (654,15.0,14.0,65.0,6.7,2.6,2,98,2.9,1.3,0.0,441,0,"Nuts & Seeds",False),
    "cashews":          (553,18.0,30.0,44.0,3.3,5.9,12,37,6.7,0.5,0.0,660,0,"Nuts & Seeds",False),
    "peanuts":          (567,26.0,16.0,49.0,8.5,4.0,18,92,4.6,0.0,0.0,705,0,"Nuts & Seeds",False),
    "flaxseeds":        (534,18.3,28.9,42.2,27.3,1.6,30,255,5.7,0.6,0.0,813,0,"Nuts & Seeds",False),
    "chia seeds":       (486,16.5,42.1,30.7,34.4,0.0,16,631,7.7,1.6,0.0,407,0,"Nuts & Seeds",False),
    "sesame seeds":     (573,17.7,23.5,50.0,11.8,0.3,11,975,14.6,0.0,0.0,468,0,"Nuts & Seeds",True),
    # OILS & FATS
    "olive oil":        (884,0.0,0.0,100.0,0.0,0.0,2,1,0.6,0.0,0.0,1,0,"Oils & Fats",False),
    "coconut oil":      (862,0.0,0.0,100.0,0.0,0.0,0,0,0.0,0.0,0.0,0,0,"Oils & Fats",True),
    "ghee clarified":   (900,0.0,0.0,99.5,0.0,0.0,0,0,0.0,0.0,0.0,0,256,"Oils & Fats",True),
    # BEVERAGES
    "tea with milk":    (15,0.5,2.0,0.4,0.0,2.0,10,20,0.0,0.1,0.0,55,2,"Beverages",True),
    "black coffee":     (5,0.3,0.0,0.0,0.0,0.0,5,5,0.1,0.0,0.0,49,0,"Beverages",False),
    "lassi":            (80,3.0,12.0,2.0,0.0,11.0,54,110,0.1,0.2,0.1,145,8,"Beverages",True),
    "mango juice":      (60,0.4,14.0,0.2,0.5,13.0,10,11,0.2,20.0,0.0,100,0,"Beverages",True),
    "coconut water":    (19,0.7,3.7,0.2,1.1,2.6,105,24,0.3,2.4,0.0,250,0,"Beverages",True),
    "orange juice":     (45,0.7,10.4,0.2,0.2,8.4,1,11,0.2,50.0,0.0,200,0,"Beverages",False),
    "protein shake":    (120,24.0,8.0,2.0,0.5,5.0,150,200,2.0,0.0,0.0,300,30,"Beverages",False),
    "green tea":        (1,0.2,0.0,0.0,0.0,0.0,0,0,0.0,0.0,0.0,27,0,"Beverages",False),
    # SNACKS & PROCESSED
    "samosa":           (262,5.0,28.0,15.0,2.0,1.0,410,20,1.5,3.0,0.0,150,0,"Snacks & Processed",True),
    "vada pav":         (290,6.5,38.0,13.0,2.5,2.0,520,25,1.5,5.0,0.0,170,0,"Snacks & Processed",True),
    "pav bhaji":        (220,7.0,28.0,9.0,3.0,3.5,480,40,1.5,10.0,0.0,250,10,"Snacks & Processed",True),
    "pizza":            (266,11.0,33.0,10.0,2.3,3.6,598,200,2.0,0.0,0.0,172,17,"Snacks & Processed",False),
    "burger":           (295,17.0,24.0,14.0,1.0,5.0,485,100,2.5,2.0,0.2,250,50,"Snacks & Processed",False),
    "french fries":     (312,3.4,41.0,15.0,3.8,0.3,210,11,1.1,6.0,0.0,579,0,"Snacks & Processed",False),
    "chips crisps":     (536,7.0,53.0,34.0,4.8,0.3,525,20,1.4,12.0,0.0,1200,0,"Snacks & Processed",False),
    "dhokla":           (160,5.0,25.0,5.0,1.5,3.0,380,30,1.0,5.0,0.0,120,0,"Snacks & Processed",True),
    "bhel puri":        (195,4.5,32.0,6.0,2.5,3.5,420,25,1.5,8.0,0.0,150,0,"Snacks & Processed",True),
    # SWEETS & DESSERTS
    "gulab jamun":      (316,5.3,45.0,13.0,0.5,40.0,90,90,0.8,0.0,0.0,80,20,"Sweets & Desserts",True),
    "jalebi":           (360,1.6,65.0,10.0,0.5,50.0,25,20,0.5,0.0,0.0,60,0,"Sweets & Desserts",True),
    "rasgulla":         (186,4.5,36.0,3.5,0.0,35.0,35,80,0.3,0.0,0.1,50,10,"Sweets & Desserts",True),
    "kheer":            (150,4.0,23.0,5.0,0.0,18.0,60,130,0.3,0.5,0.3,150,18,"Sweets & Desserts",True),
    "dark chocolate":   (546,5.0,60.0,31.0,11.0,48.0,20,73,11.9,0.0,0.0,559,3,"Sweets & Desserts",False),
    "ice cream":        (207,3.5,23.0,11.0,0.7,21.0,80,128,0.1,0.5,0.4,199,44,"Sweets & Desserts",False),
    "halwa":            (410,5.0,55.0,19.0,2.0,35.0,120,30,1.2,0.0,0.0,100,30,"Sweets & Desserts",True),
    "ladoo":            (450,7.0,60.0,20.0,3.0,35.0,80,60,2.0,0.0,0.0,180,20,"Sweets & Desserts",True),
}

# ─────────────────────────────────────────────
# RDI (ICMR India)
# ─────────────────────────────────────────────
RDI = {
    "Male":   {"calories":2500,"protein_g":60,"carbs_g":375,"fat_g":65,"fiber_g":40,
               "calcium_mg":600,"iron_mg":17,"vitC_mg":40,"sodium_mg":2000},
    "Female": {"calories":2000,"protein_g":55,"carbs_g":330,"fat_g":55,"fiber_g":35,
               "calcium_mg":600,"iron_mg":21,"vitC_mg":40,"sodium_mg":2000},
}

MACRO_PRESETS = {
    "Weight Loss":          {"protein":0.35,"carbs":0.35,"fat":0.30},
    "Maintenance":          {"protein":0.25,"carbs":0.50,"fat":0.25},
    "Muscle Gain":          {"protein":0.30,"carbs":0.45,"fat":0.25},
    "Keto":                 {"protein":0.25,"carbs":0.05,"fat":0.70},
    "High Carb Endurance":  {"protein":0.20,"carbs":0.60,"fat":0.20},
}

ACTIVITY_MULT = {
    "Sedentary (desk job, no exercise)":      1.2,
    "Lightly Active (1-3 days/week)":         1.375,
    "Moderately Active (3-5 days/week)":      1.55,
    "Very Active (6-7 days/week)":            1.725,
    "Extra Active (physical job + exercise)": 1.9,
}

LOW_CALORIE_FOODS = [
    "🥒 Cucumber (~15 kcal)","🥗 Green Salad (~20 kcal)","🍅 Tomato (~18 kcal)",
    "🍓 Strawberry (~32 kcal)","🍉 Watermelon (~30 kcal)","🥦 Broccoli (~34 kcal)",
    "🥕 Carrot (~41 kcal)","🍊 Orange (~47 kcal)","🍏 Apple (~52 kcal)",
]

# ─────────────────────────────────────────────
# DATABASE SETUP
# ─────────────────────────────────────────────
DB_PATH = "calorie_tracker_v2.db"

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_conn(); c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL, password TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS profiles (
        username TEXT PRIMARY KEY, age INTEGER, height_cm REAL,
        weight_kg REAL, gender TEXT, activity TEXT,
        goal TEXT, calorie_limit INTEGER, macro_preset TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS meals (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT,
        food TEXT, quantity_g REAL, calories REAL,
        protein_g REAL, carbs_g REAL, fat_g REAL, fiber_g REAL,
        meal_type TEXT, diet_type TEXT, date TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS water_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT, glasses INTEGER, date TEXT)""")
    conn.commit(); conn.close()

# ─────────────────────────────────────────────
# AUTH HELPERS
# ─────────────────────────────────────────────
def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def signup_user(uname, pw):
    conn = get_conn(); c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username,password) VALUES (?,?)",(uname.strip(),hash_pw(pw)))
        conn.commit(); return True
    except sqlite3.IntegrityError: return False
    finally: conn.close()

def login_user(uname, pw):
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT password FROM users WHERE username=?",(uname.strip(),))
    row = c.fetchone(); conn.close()
    return row and row[0]==hash_pw(pw)

# ─────────────────────────────────────────────
# PROFILE HELPERS
# ─────────────────────────────────────────────
def calc_tdee(weight_kg, height_cm, age, gender, activity, goal):
    if gender=="Male":
        bmr = 10*weight_kg + 6.25*height_cm - 5*age + 5
    else:
        bmr = 10*weight_kg + 6.25*height_cm - 5*age - 161
    tdee = int(bmr * ACTIVITY_MULT.get(activity, 1.55))
    adj = {"Lose Weight Fast":-500,"Lose Weight Gradually":-250,
           "Maintain Weight":0,"Gain Muscle":+250,"Bulk":+500}
    return max(1200, tdee + adj.get(goal, 0))

def save_profile(uname, age, height_cm, weight_kg, gender, activity, goal, macro_preset):
    limit = calc_tdee(weight_kg, height_cm, age, gender, activity, goal)
    conn = get_conn(); c = conn.cursor()
    c.execute("""INSERT INTO profiles
        (username,age,height_cm,weight_kg,gender,activity,goal,calorie_limit,macro_preset)
        VALUES (?,?,?,?,?,?,?,?,?)
        ON CONFLICT(username) DO UPDATE SET
        age=excluded.age, height_cm=excluded.height_cm, weight_kg=excluded.weight_kg,
        gender=excluded.gender, activity=excluded.activity, goal=excluded.goal,
        calorie_limit=excluded.calorie_limit, macro_preset=excluded.macro_preset""",
        (uname,age,height_cm,weight_kg,gender,activity,goal,limit,macro_preset))
    conn.commit(); conn.close(); return limit

def load_profile(uname):
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT age,height_cm,weight_kg,gender,activity,goal,calorie_limit,macro_preset FROM profiles WHERE username=?",(uname,))
    row = c.fetchone(); conn.close(); return row

# ─────────────────────────────────────────────
# MEAL HELPERS
# ─────────────────────────────────────────────
def add_meal(uname, food, qty, cal, prot, carbs, fat, fiber, meal_type, diet_type):
    conn = get_conn(); c = conn.cursor()
    c.execute("""INSERT INTO meals
        (username,food,quantity_g,calories,protein_g,carbs_g,fat_g,fiber_g,meal_type,diet_type,date)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (uname,food,qty,cal,prot,carbs,fat,fiber,meal_type,diet_type,str(date.today())))
    conn.commit(); conn.close()

def get_meals(uname, for_date=None, diet_filter=None):
    conn = get_conn(); c = conn.cursor()
    d = for_date or str(date.today())
    q = "SELECT food,quantity_g,calories,protein_g,carbs_g,fat_g,fiber_g,meal_type,diet_type FROM meals WHERE username=? AND date=?"
    params = [uname, d]
    if diet_filter and diet_filter!="All":
        q += " AND diet_type=?"; params.append(diet_filter)
    c.execute(q+" ORDER BY id", params)
    rows = c.fetchall(); conn.close(); return rows

def get_weekly_data(uname):
    conn = get_conn(); c = conn.cursor()
    result = {}
    today = date.today()
    for i in range(6,-1,-1):
        d = (today-timedelta(days=i)).isoformat()
        c.execute("""SELECT COALESCE(SUM(calories),0),COALESCE(SUM(protein_g),0),
                            COALESCE(SUM(carbs_g),0),COALESCE(SUM(fat_g),0)
                     FROM meals WHERE username=? AND date=?""",(uname,d))
        row = c.fetchone()
        result[d] = {"cal":row[0],"protein":row[1],"carbs":row[2],"fat":row[3]}
    conn.close(); return result

# ─────────────────────────────────────────────
# WATER HELPERS
# ─────────────────────────────────────────────
def get_water(uname):
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT COALESCE(SUM(glasses),0) FROM water_log WHERE username=? AND date=?",(uname,str(date.today())))
    row = c.fetchone(); conn.close()
    return row[0] if row else 0

def add_water(uname, glasses):
    conn = get_conn(); c = conn.cursor()
    c.execute("INSERT INTO water_log (username,glasses,date) VALUES (?,?,?)",(uname,glasses,str(date.today())))
    conn.commit(); conn.close()

# ─────────────────────────────────────────────
# NUTRITION LOOKUP
# ─────────────────────────────────────────────
def get_nutrition(food_name, qty_g):
    key = food_name.strip().lower()
    if key in FOOD_DB:
        v = FOOD_DB[key]; f = qty_g/100
        return {
            "calories":f*v[0],"protein_g":f*v[1],"carbs_g":f*v[2],"fat_g":f*v[3],
            "fiber_g":f*v[4],"sugar_g":f*v[5],"sodium_mg":f*v[6],"calcium_mg":f*v[7],
            "iron_mg":f*v[8],"vitC_mg":f*v[9],"vitD_mcg":f*v[10],
            "potassium_mg":f*v[11],"cholesterol_mg":f*v[12],
            "category":v[13],"is_indian":v[14],
        }
    f = qty_g/100
    return {"calories":200*f,"protein_g":8*f,"carbs_g":25*f,"fat_g":5*f,
            "fiber_g":2*f,"sugar_g":0,"sodium_mg":100*f,"calcium_mg":0,
            "iron_mg":0,"vitC_mg":0,"vitD_mcg":0,"potassium_mg":0,
            "cholesterol_mg":0,"category":"Unknown","is_indian":False}

# ─────────────────────────────────────────────
# UI COMPONENTS
# ─────────────────────────────────────────────
def metric_card(label, value, unit="", border_color="#22C55E"):
    st.markdown(f"""<div class="metric-card" style="border-left-color:{border_color}">
      <div class="metric-label">{label}</div>
      <div class="metric-value">{value}</div>
      <div class="metric-unit">{unit}</div>
    </div>""", unsafe_allow_html=True)

def prog_bar(consumed, limit):
    pct = min(consumed/limit*100,100) if limit>0 else 0
    color = "#22C55E" if pct<85 else ("#F59E0B" if pct<100 else "#EF4444")
    st.markdown(f"""<div class="prog-outer">
      <div class="prog-inner" style="width:{pct:.1f}%;background:{color};"></div>
    </div>
    <p style="color:#6B7280;font-size:0.78rem;margin-top:0.3rem;">
      {consumed:.0f} / {limit} kcal ({pct:.1f}%)
    </p>""", unsafe_allow_html=True)

def chart_style(ax, fig):
    fig.patch.set_facecolor("white"); ax.set_facecolor("#F9FAFB")
    for spine in ["top","right"]: ax.spines[spine].set_visible(False)
    for spine in ["left","bottom"]: ax.spines[spine].set_color("#E5E7EB")
    ax.tick_params(colors="#6B7280", labelsize=9)
    ax.grid(axis="y", color="#E5E7EB", linewidth=0.7, zorder=0)
    ax.title.set_color("#14532D"); ax.title.set_fontweight("bold"); ax.title.set_fontsize(11)

# ─────────────────────────────────────────────
# PAGE: LOGIN
# ─────────────────────────────────────────────
def page_login():
    st.markdown('<p class="app-logo">🥗 AI Calorie Tracker</p>', unsafe_allow_html=True)
    st.markdown("## Welcome Back 👋")
    st.markdown('<p style="color:#6B7280;margin-bottom:1.5rem;">Sign in to continue your nutrition journey.</p>', unsafe_allow_html=True)
    with st.form("login_form"):
        uname = st.text_input("Username")
        pw    = st.text_input("Password", type="password")
        sub   = st.form_submit_button("🔑 Login")
    if sub:
        if not uname or not pw: st.error("Please fill all fields.")
        elif login_user(uname, pw):
            st.session_state.update({"logged_in":True,"username":uname.strip()})
            st.success(f"Welcome back, **{uname}**! 🎉"); st.rerun()
        else: st.error("❌ Invalid username or password.")

# ─────────────────────────────────────────────
# PAGE: SIGNUP
# ─────────────────────────────────────────────
def page_signup():
    st.markdown('<p class="app-logo">🥗 AI Calorie Tracker</p>', unsafe_allow_html=True)
    st.markdown("## Create Account 🚀")
    with st.form("signup_form"):
        uname   = st.text_input("Username")
        pw      = st.text_input("Password", type="password")
        confirm = st.text_input("Confirm Password", type="password")
        sub     = st.form_submit_button("✨ Create Account")
    if sub:
        if not uname or not pw: st.error("All fields required.")
        elif len(pw)<6: st.error("Password must be at least 6 characters.")
        elif pw!=confirm: st.error("Passwords don't match.")
        elif signup_user(uname,pw): st.success("Account created! Please log in. ✅")
        else: st.error("Username already taken.")

# ─────────────────────────────────────────────
# PAGE: DAILY LOG
# ─────────────────────────────────────────────
def page_daily_log():
    uname   = st.session_state["username"]
    profile = load_profile(uname)
    cal_limit = profile[6] if profile else 2000

    st.markdown(f"## 🍽️ Daily Log")
    st.markdown(f'<p style="color:#6B7280;">📅 {date.today().strftime("%A, %d %B %Y")}</p>', unsafe_allow_html=True)

    meals = get_meals(uname)
    total = {k: round(sum(m[i] for m in meals),1)
             for i,k in enumerate(["calories","protein_g","carbs_g","fat_g","fiber_g"],2)}
    water = get_water(uname)

    # Top metrics
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: metric_card("🔥 Calories",f"{total['calories']}","kcal")
    with c2: metric_card("💪 Protein", f"{total['protein_g']}","g","#0D9488")
    with c3: metric_card("🌾 Carbs",   f"{total['carbs_g']}",  "g","#F59E0B")
    with c4: metric_card("🫒 Fat",     f"{total['fat_g']}",    "g","#8B5CF6")
    with c5: metric_card("💧 Water",   f"{water}",             "glasses","#3B82F6")

    st.markdown("**Calorie Progress**")
    prog_bar(total["calories"], cal_limit)

    # AI warning / success
    if total["calories"] > cal_limit:
        over = round(total["calories"]-cal_limit,1)
        st.markdown(f"""<div class="warn-banner">⚠️ <strong>Over limit by {over} kcal</strong><br/>
        🤖 <em>AI is analyzing your diet and suggesting improvements...</em><br/>
        Try: {" | ".join(LOW_CALORIE_FOODS[:4])}</div>""", unsafe_allow_html=True)
    elif total["calories"]>0:
        st.markdown('<div class="success-banner">✅ Within your daily calorie budget. Keep it up!</div>', unsafe_allow_html=True)

    st.markdown("---")

    # Add meal form
    st.markdown("### ➕ Add Meal")
    food_list = sorted(FOOD_DB.keys())
    with st.form("meal_form", clear_on_submit=True):
        c1,c2 = st.columns([3,1])
        with c1:
            food_sel   = st.selectbox("Select Food", ["-- select --"]+food_list)
            custom_food= st.text_input("Or type custom food name")
        with c2:
            qty = st.number_input("Quantity (g)", min_value=1.0, max_value=3000.0, value=100.0, step=10.0)
        c3,c4 = st.columns(2)
        with c3: meal_type = st.selectbox("Meal Type",["Breakfast","Morning Snack","Lunch","Evening Snack","Dinner"])
        with c4: diet_type = st.selectbox("Diet Type",["Veg","Non-Veg","Dairy-Free"])
        add_btn = st.form_submit_button("➕ Add to Log")

    if add_btn:
        fname = custom_food.strip() if custom_food.strip() else (food_sel if food_sel!="-- select --" else "")
        if not fname: st.warning("Please select or type a food name.")
        else:
            n = get_nutrition(fname, qty)
            add_meal(uname,fname,qty,n["calories"],n["protein_g"],n["carbs_g"],n["fat_g"],n["fiber_g"],meal_type,diet_type)
            st.success(f"✅ Added **{fname}** ({qty}g) → {round(n['calories'],1)} kcal | P:{round(n['protein_g'],1)}g C:{round(n['carbs_g'],1)}g F:{round(n['fat_g'],1)}g")
            st.rerun()

    # Nutrition preview
    if "preview_food" not in st.session_state:
        st.session_state.preview_food = food_list[0]

    # Water tracker
    st.markdown("---")
    st.markdown("### 💧 Water Intake")
    cw1, cw2 = st.columns([1,2])
    with cw1:
        g_add = st.number_input("Add glasses (250ml)", min_value=1, max_value=20, value=1)
        if st.button("💧 Log Water"): add_water(uname, g_add); st.rerun()
    with cw2:
        goal_g = 8; pct_w = min(water/goal_g*100,100)
        st.markdown(f"**{water} / {goal_g} glasses** {'🎯' if water>=goal_g else ''}")
        st.markdown(f"""<div class="prog-outer">
        <div class="prog-inner" style="width:{pct_w:.0f}%;background:linear-gradient(90deg,#3B82F6,#0D9488);"></div>
        </div>""", unsafe_allow_html=True)

    # Food image
    st.markdown("---")
    st.markdown("### 📷 Food Image (Optional)")
    uploaded = st.file_uploader("Upload meal photo", type=["jpg","jpeg","png","webp"])
    if uploaded:
        c_img,c_info = st.columns([1,2])
        with c_img: st.image(Image.open(uploaded), use_container_width=True)
        with c_info:
            st.markdown("""<div class="info-banner">🤖 <strong>AI Image Analysis</strong><br/>
            Image received! In a production version, a computer vision model would automatically
            detect food items and prefill nutrition values. Stay tuned!</div>""", unsafe_allow_html=True)

    # Today's meals list
    st.markdown("---")
    st.markdown("### 📋 Today's Meals")
    diet_f = st.radio("Filter:", ["All","Veg","Non-Veg","Dairy-Free"], horizontal=True)
    filtered = get_meals(uname, diet_filter=diet_f)
    if not filtered:
        st.info("No meals logged yet today.")
    else:
        icons = {"Breakfast":"🌅","Morning Snack":"🌤️","Lunch":"☀️","Evening Snack":"🌇","Dinner":"🌙"}
        grouped = {}
        for m in filtered: grouped.setdefault(m[7],[]).append(m)
        for mtype, items in grouped.items():
            st.markdown(f'<div style="color:#166534;font-weight:700;font-family:Poppins;font-size:0.95rem;margin:0.8rem 0 0.3rem;">{icons.get(mtype,"🍽️")} {mtype}</div>', unsafe_allow_html=True)
            for food,qty,cal,prot,carbs,fat,fiber,mt,dt in items:
                bc = "badge-veg" if dt=="Veg" else ("badge-nonveg" if dt=="Non-Veg" else "badge-dairy")
                st.markdown(f"""<div class="food-row">
                <strong>{food.title()}</strong> · {qty}g ·
                <span class="badge badge-cal">{round(cal,0):.0f} kcal</span>
                &nbsp; P:{round(prot,1)}g &nbsp; C:{round(carbs,1)}g &nbsp; F:{round(fat,1)}g &nbsp; Fiber:{round(fiber,1)}g
                &nbsp;<span class="badge {bc}">{dt}</span>
                </div>""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# PAGE: NUTRITION SUMMARY
# ─────────────────────────────────────────────
def page_nutrition_summary():
    uname   = st.session_state["username"]
    profile = load_profile(uname)
    cal_lim = profile[6] if profile else 2000
    mp      = profile[7] if profile else "Maintenance"

    st.markdown("## 📊 Nutrition Summary")
    meals = get_meals(uname)
    if not meals:
        st.info("No meals logged today. Head to Daily Log to add food!"); return

    total = {k: round(sum(m[i] for m in meals),1)
             for i,k in enumerate(["calories","protein_g","carbs_g","fat_g","fiber_g"],2)}

    preset = MACRO_PRESETS.get(mp, MACRO_PRESETS["Maintenance"])
    targets = {
        "protein_g": round(cal_lim*preset["protein"]/4),
        "carbs_g":   round(cal_lim*preset["carbs"]/4),
        "fat_g":     round(cal_lim*preset["fat"]/9),
    }

    col_chart, col_bars = st.columns([1,1])
    with col_chart:
        fig, ax = plt.subplots(figsize=(4,4), facecolor="white")
        vals   = [max(total["protein_g"],0.1), max(total["carbs_g"],0.1), max(total["fat_g"],0.1)]
        lbls   = [f'Protein\n{total["protein_g"]}g',f'Carbs\n{total["carbs_g"]}g',f'Fat\n{total["fat_g"]}g']
        colors = ["#3B82F6","#F59E0B","#8B5CF6"]
        wedges,texts,autos = ax.pie(vals,labels=lbls,colors=colors,autopct="%1.0f%%",
                                     startangle=90,pctdistance=0.75,
                                     wedgeprops={"edgecolor":"white","linewidth":2})
        for t in texts: t.set_fontsize(9); t.set_color("#374151")
        for a in autos: a.set_fontsize(8); a.set_color("white"); a.set_fontweight("bold")
        ax.add_patch(plt.Circle((0,0),0.55,fc="white"))
        ax.text(0,0,f'{total["calories"]}\nkcal',ha="center",va="center",
                fontsize=11,color="#14532D",fontweight="bold")
        ax.set_title("Macro Breakdown", fontsize=12, color="#14532D", fontweight="bold", pad=10)
        fig.patch.set_facecolor("white")
        st.pyplot(fig); plt.close(fig)

    with col_bars:
        st.markdown(f"**Macro Preset: {mp}**")
        st.markdown("")
        for nutrient, label, color in [
            ("protein_g","💪 Protein","#3B82F6"),
            ("carbs_g",  "🌾 Carbs",  "#F59E0B"),
            ("fat_g",    "🫒 Fat",    "#8B5CF6"),
        ]:
            consumed = total[nutrient]; target = targets[nutrient]
            pct = min(consumed/target*100,100) if target>0 else 0
            st.markdown(f"**{label}**: {consumed}g / {int(target)}g")
            st.markdown(f"""<div class="prog-outer">
            <div class="prog-inner" style="width:{pct:.1f}%;background:{color};"></div>
            </div>""", unsafe_allow_html=True)
            st.markdown("")

    # Meal type breakdown table
    st.markdown("---")
    st.markdown("### Breakdown by Meal Type")
    grouped = {}
    for m in meals: grouped.setdefault(m[7],[]).append(m)
    rows = []
    for mtype, items in grouped.items():
        rows.append({"Meal":mtype,"Items":len(items),
                     "Calories":round(sum(m[2] for m in items),1),
                     "Protein(g)":round(sum(m[3] for m in items),1),
                     "Carbs(g)":round(sum(m[4] for m in items),1),
                     "Fat(g)":round(sum(m[5] for m in items),1),
                     "Fiber(g)":round(sum(m[6] for m in items),1)})
    st.dataframe(pd.DataFrame(rows).set_index("Meal"), use_container_width=True)

# ─────────────────────────────────────────────
# PAGE: GOAL TRACKER
# ─────────────────────────────────────────────
def page_goal_tracker():
    uname   = st.session_state["username"]
    profile = load_profile(uname)
    if not profile:
        st.warning("⚠️ Please set up your profile first."); return

    age,height,weight,gender,activity,goal,cal_lim,mp = profile
    st.markdown("## 🎯 Goal Tracker")

    # Header cards
    c1,c2,c3 = st.columns(3)
    with c1: metric_card("🎯 Daily Target", cal_lim, "kcal")
    with c2: metric_card("⚖️ Weight", weight, "kg")
    with c3: metric_card("📌 Goal", goal, "")

    # Today vs goal
    meals    = get_meals(uname)
    consumed = round(sum(m[2] for m in meals),1)
    remaining= max(0, cal_lim-consumed)
    over     = max(0, consumed-cal_lim)
    st.markdown("### Today's Progress")
    c1,c2,c3 = st.columns(3)
    with c1: metric_card("🔥 Consumed",  consumed,   "kcal", "#EF4444" if consumed>cal_lim else "#22C55E")
    with c2: metric_card("⚡ Remaining", remaining,  "kcal", "#22C55E")
    with c3: metric_card("⚠️ Over",      over,       "kcal", "#EF4444" if over>0 else "#9CA3AF")
    prog_bar(consumed, cal_lim)

    # Macro targets
    st.markdown("---")
    st.markdown("### 🥗 Macro Distribution Goals")
    preset_key = mp if mp in MACRO_PRESETS else "Maintenance"
    ratios = MACRO_PRESETS[preset_key]
    st.markdown(f"*Preset: **{preset_key}***")
    c1,c2,c3 = st.columns(3)
    with c1: metric_card("💪 Protein Target", f'{round(cal_lim*ratios["protein"]/4)}', "g/day", "#3B82F6")
    with c2: metric_card("🌾 Carbs Target",   f'{round(cal_lim*ratios["carbs"]/4)}',   "g/day", "#F59E0B")
    with c3: metric_card("🫒 Fat Target",     f'{round(cal_lim*ratios["fat"]/9)}',     "g/day", "#8B5CF6")

    # TDEE table
    st.markdown("---")
    st.markdown("### 📐 TDEE Calculation")
    bmr = round(10*weight+6.25*height-5*age+(5 if gender=="Male" else -161))
    mult= ACTIVITY_MULT.get(activity,1.55)
    tdee= round(bmr*mult)
    adj = cal_lim - tdee
    data = pd.DataFrame({
        "Metric":["BMR","Activity Multiplier","TDEE (Maintenance)","Goal Adjustment","Final Target"],
        "Value": [f"{bmr} kcal",f"× {mult}",f"{tdee} kcal",f"{adj:+d} kcal",f"{cal_lim} kcal"]
    })
    st.dataframe(data.set_index("Metric"), use_container_width=True)

# ─────────────────────────────────────────────
# PAGE: FOOD DATABASE
# ─────────────────────────────────────────────
def page_food_db():
    st.markdown("## 🔍 Food Database")
    st.markdown(f'<p style="color:#6B7280;">{len(FOOD_DB)} foods with full macro + micronutrient data.</p>', unsafe_allow_html=True)

    c1,c2 = st.columns([3,2])
    with c1: search = st.text_input("🔍 Search", placeholder="e.g. chicken, mango, oats…")
    with c2: cat_f  = st.selectbox("Category", ["All"]+sorted(set(v[13] for v in FOOD_DB.values())))

    rows = []
    for name,v in FOOD_DB.items():
        if search and search.lower() not in name: continue
        if cat_f!="All" and v[13]!=cat_f: continue
        rows.append({"Food":name.title(),"Category":v[13],"Cal/100g":v[0],
                     "Protein":f"{v[1]}g","Carbs":f"{v[2]}g","Fat":f"{v[3]}g",
                     "Fiber":f"{v[4]}g","Calcium":f"{v[7]}mg","Iron":f"{v[8]}mg",
                     "Vit C":f"{v[9]}mg","🇮🇳":"✅" if v[14] else ""})
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, height=480)
        st.caption(f"Showing {len(rows)} / {len(FOOD_DB)} foods")
    else:
        st.info("No foods found.")

    # Quick lookup
    st.markdown("---")
    st.markdown("### ⚡ Quick Nutrition Lookup")
    la,lb,lc = st.columns([3,1,1])
    with la: lf = st.selectbox("Food", sorted(FOOD_DB.keys()), key="lf")
    with lb: lq = st.number_input("Grams", min_value=1.0, value=100.0, key="lq")
    with lc: st.markdown("<br/>",unsafe_allow_html=True); lb_btn = st.button("🔍 Look Up")
    if lb_btn:
        n = get_nutrition(lf, lq)
        cols = st.columns(7)
        for col,(lbl,val) in zip(cols,[
            ("🔥 Calories",f'{round(n["calories"],1)} kcal'),
            ("💪 Protein",f'{round(n["protein_g"],1)}g'),
            ("🌾 Carbs",f'{round(n["carbs_g"],1)}g'),
            ("🫒 Fat",f'{round(n["fat_g"],1)}g'),
            ("🌿 Fiber",f'{round(n["fiber_g"],1)}g'),
            ("🦴 Calcium",f'{round(n["calcium_mg"],1)}mg'),
            ("🍊 Vit C",f'{round(n["vitC_mg"],1)}mg'),
        ]):
            with col: st.markdown(f'<div class="metric-card" style="padding:0.8rem;"><div class="metric-label">{lbl}</div><div class="metric-value" style="font-size:1rem;">{val}</div></div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────
# PAGE: WEEKLY REPORT
# ─────────────────────────────────────────────
def page_weekly_report():
    uname   = st.session_state["username"]
    profile = load_profile(uname)
    cal_lim = profile[6] if profile else 2000

    st.markdown("## 📅 Weekly Report")
    weekly  = get_weekly_data(uname)
    dates   = list(weekly.keys())
    labels  = [d[-5:] for d in dates]
    cals    = [weekly[d]["cal"]     for d in dates]
    prots   = [weekly[d]["protein"] for d in dates]
    carbs   = [weekly[d]["carbs"]   for d in dates]
    fats    = [weekly[d]["fat"]     for d in dates]

    col1,col2 = st.columns(2)
    with col1:
        # Calorie trend
        fig,ax = plt.subplots(figsize=(6,3.5)); chart_style(ax,fig)
        bar_colors = ["#EF4444" if c>cal_lim else "#22C55E" for c in cals]
        ax.bar(labels, cals, color=bar_colors, alpha=0.85, width=0.55, zorder=3)
        ax.axhline(cal_lim, color="#F59E0B", linestyle="--", linewidth=1.5, label=f"Limit ({cal_lim})")
        for i,v in enumerate(cals):
            if v>0: ax.text(i,v+20,f"{int(v)}",ha="center",va="bottom",fontsize=8,color="#374151",fontweight="bold")
        ax.set_title("Daily Calorie Intake"); ax.set_ylabel("kcal")
        ax.legend(fontsize=8); fig.tight_layout(); st.pyplot(fig); plt.close(fig)

    with col2:
        # Stacked macro bar
        fig,ax = plt.subplots(figsize=(6,3.5)); chart_style(ax,fig)
        x = np.arange(len(labels)); w = 0.55
        ax.bar(x, prots, w, label="Protein", color="#3B82F6", alpha=0.85, zorder=3)
        ax.bar(x, carbs, w, bottom=prots, label="Carbs", color="#F59E0B", alpha=0.85, zorder=3)
        ax.bar(x, fats,  w, bottom=[p+c for p,c in zip(prots,carbs)], label="Fat", color="#8B5CF6", alpha=0.85, zorder=3)
        ax.set_xticks(x); ax.set_xticklabels(labels)
        ax.set_title("Macro Breakdown (g)"); ax.set_ylabel("grams")
        ax.legend(fontsize=8); fig.tight_layout(); st.pyplot(fig); plt.close(fig)

    # Stats
    st.markdown("---")
    st.markdown("### 📊 Weekly Stats")
    total_wk  = sum(cals); avg_day = round(total_wk/7)
    days_over = sum(1 for c in cals if c>cal_lim)
    days_good = sum(1 for c in cals if 0<c<=cal_lim)
    streak    = 0
    for c in reversed(cals):
        if 0<c<=cal_lim: streak+=1
        else: break

    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: metric_card("Total Calories",  f"{int(total_wk)}", "kcal")
    with c2: metric_card("Daily Average",   f"{int(avg_day)}",  "kcal/day")
    with c3: metric_card("Days Logged",     sum(1 for c in cals if c>0), "days")
    with c4: metric_card("Over Limit",      days_over, "days ⚠️", "#EF4444")
    with c5: metric_card("Streak",          streak,    "days ✅", "#22C55E")

    # Best & worst
    if any(c>0 for c in cals):
        best_i  = min((i for i,c in enumerate(cals) if c>0), key=lambda i:abs(cals[i]-cal_lim))
        worst_i = max(range(len(cals)), key=lambda i:cals[i])
        c1,c2 = st.columns(2)
        with c1: st.markdown(f'<div class="success-banner">🏆 <strong>Best Day:</strong> {dates[best_i]} — {int(cals[best_i])} kcal</div>', unsafe_allow_html=True)
        with c2: st.markdown(f'<div class="warn-banner">📈 <strong>Highest Intake:</strong> {dates[worst_i]} — {int(cals[worst_i])} kcal</div>', unsafe_allow_html=True)

    # AI insight
    st.markdown("---")
    st.markdown("### 🤖 AI Weekly Insight")
    if days_over>=5:
        msg = "You exceeded your limit most days this week. Focus on portion control, reduce fried/processed foods, and snack on fruits or salads."; cls="warn-banner"
    elif days_over>=3:
        msg = "You went over your limit several days. Meal prepping and mindful eating can help you stay on track consistently."; cls="amber-banner"
    elif avg_day>0:
        msg = "Great week! You stayed close to your calorie target consistently. Keep it up — consistency builds lasting results! 🎉"; cls="success-banner"
    else:
        msg = "No meals logged this week yet. Start tracking your meals to unlock personalized AI insights!"; cls="info-banner"
    st.markdown(f'<div class="{cls}">🤖 {msg}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────
# PAGE: DIET ASSESSMENT
# ─────────────────────────────────────────────
def page_diet_assessment():
    uname   = st.session_state["username"]
    profile = load_profile(uname)
    gender  = profile[3] if profile else "Male"

    st.markdown("## 🧪 Diet Assessment")
    st.markdown('<p style="color:#6B7280;">Nutrient gap analysis vs ICMR India Reference Daily Intakes</p>', unsafe_allow_html=True)

    meals = get_meals(uname)
    if not meals:
        st.info("No meals logged today. Add food in the Daily Log first!"); return

    # Sum all nutrients
    totals = {k:0.0 for k in ["calories","protein_g","carbs_g","fat_g","fiber_g",
                                "calcium_mg","iron_mg","vitC_mg","sodium_mg"]}
    for food,qty,*_ in meals:
        n = get_nutrition(food, qty)
        for key in totals:
            totals[key] += n.get(key, 0)

    rdi = RDI.get(gender, RDI["Male"])
    nutrient_map = [
        ("calories",  "🔥 Calories",  "kcal"),
        ("protein_g", "💪 Protein",   "g"),
        ("carbs_g",   "🌾 Carbs",     "g"),
        ("fat_g",     "🫒 Fat",       "g"),
        ("fiber_g",   "🌿 Fiber",     "g"),
        ("calcium_mg","🦴 Calcium",   "mg"),
        ("iron_mg",   "🩸 Iron",      "mg"),
        ("vitC_mg",   "🍊 Vitamin C", "mg"),
        ("sodium_mg", "🧂 Sodium",    "mg"),
    ]

    rows = []
    for key,label,unit in nutrient_map:
        consumed = round(totals[key],1)
        target   = rdi[key]
        pct      = consumed/target*100 if target>0 else 0
        if pct<70:    status,color="❌ Deficient","#EF4444"
        elif pct<90:  status,color="⚠️ Low","#F59E0B"
        elif pct<=120:status,color="✅ Adequate","#22C55E"
        elif pct<=150:status,color="⚠️ High","#F59E0B"
        else:          status,color="🔴 Excess","#DC2626"
        rows.append((label,consumed,unit,target,pct,status,color))

    st.markdown("### Nutrient Status")
    for label,consumed,unit,target,pct,status,color in rows:
        bar_w = min(pct,100)
        st.markdown(f"""
        <div style="display:flex;align-items:center;gap:0.8rem;padding:0.55rem 0;border-bottom:1px solid #F3F4F6;">
          <div style="width:120px;font-weight:600;color:#374151;font-size:0.85rem;">{label}</div>
          <div style="width:90px;color:#374151;font-size:0.83rem;">{consumed}{unit}</div>
          <div style="width:80px;color:#9CA3AF;font-size:0.8rem;">/ {target}{unit}</div>
          <div style="flex:1;background:#F3F4F6;border-radius:50px;height:10px;overflow:hidden;">
            <div style="width:{bar_w:.0f}%;height:100%;background:{color};border-radius:50px;"></div>
          </div>
          <div style="width:55px;text-align:right;font-family:Poppins;font-size:0.8rem;color:{color};font-weight:700;">{pct:.0f}%</div>
          <div style="width:120px;font-size:0.8rem;">{status}</div>
        </div>""", unsafe_allow_html=True)

    # Recommendations
    st.markdown("---")
    st.markdown("### 💡 AI Recommendations")
    deficient = [r[0] for r in rows if "Deficient" in r[5]]
    excess    = [r[0] for r in rows if "Excess"    in r[5]]
    sodium_hi = totals["sodium_mg"] > rdi["sodium_mg"]

    if deficient:
        st.markdown(f"""<div class="warn-banner">🔴 <strong>Deficient:</strong> {', '.join(deficient)}<br/>
        Consider: spinach & palak (iron + calcium), citrus fruits (Vit C), dal & pulses (protein + fiber), dairy/paneer (calcium).</div>""", unsafe_allow_html=True)
    if sodium_hi:
        st.markdown(f"""<div class="amber-banner">🧂 <strong>High Sodium:</strong> {round(totals['sodium_mg'])}mg (limit: {rdi['sodium_mg']}mg).
        Cut back on packaged snacks, pickles, and processed foods.</div>""", unsafe_allow_html=True)
    if excess:
        st.markdown(f"""<div class="warn-banner">🔴 <strong>Excess:</strong> {', '.join(excess)}<br/>
        Consider reducing portion sizes for these nutrients.</div>""", unsafe_allow_html=True)
    if not deficient and not sodium_hi and not excess:
        st.markdown('<div class="success-banner">✅ Your nutrient intake looks well-balanced today! Keep it up.</div>', unsafe_allow_html=True)

    # Specific food suggestions
    food_suggestions = {
        "🦴 Calcium":   "Milk, Paneer, Curd, Spinach, Sesame seeds, Sardines",
        "🩸 Iron":      "Spinach, Dal, Soya chunks, Chicken, Flaxseeds, Rajma",
        "🍊 Vitamin C": "Orange, Guava, Capsicum, Strawberry, Broccoli, Papaya",
        "💪 Protein":   "Chicken breast, Eggs, Dal, Paneer, Soya chunks, Whey protein",
        "🌿 Fiber":     "Oats, Rajma, Broccoli, Apple, Chia seeds, Brown rice",
    }
    for nutrient in deficient:
        if nutrient in food_suggestions:
            st.markdown(f'<div class="info-banner">💡 <strong>Foods rich in {nutrient}:</strong> {food_suggestions[nutrient]}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────
# PAGE: PROFILE
# ─────────────────────────────────────────────
def page_profile():
    uname    = st.session_state["username"]
    existing = load_profile(uname)
    defs     = (25,170.0,70.0,"Male","Moderately Active (3-5 days/week)","Maintain Weight","Maintenance")
    if existing:
        defs = (existing[0],existing[1],existing[2],
                existing[3] if existing[3] in ["Male","Female"] else "Male",
                existing[4] if existing[4] in ACTIVITY_MULT else list(ACTIVITY_MULT.keys())[2],
                existing[5] if existing[5] in ["Lose Weight Fast","Lose Weight Gradually","Maintain Weight","Gain Muscle","Bulk"] else "Maintain Weight",
                existing[7] if existing[7] in MACRO_PRESETS else "Maintenance")

    st.markdown("## 👤 Your Profile")
    with st.form("profile_form"):
        c1,c2 = st.columns(2)
        with c1:
            age    = st.number_input("Age (years)", min_value=10, max_value=100, value=int(defs[0]))
            height = st.number_input("Height (cm)", min_value=100.0, max_value=250.0, value=float(defs[1]), step=0.5)
            gender = st.selectbox("Gender", ["Male","Female"], index=["Male","Female"].index(defs[3]))
        with c2:
            weight   = st.number_input("Weight (kg)", min_value=20.0, max_value=300.0, value=float(defs[2]), step=0.5)
            activity = st.selectbox("Activity Level", list(ACTIVITY_MULT.keys()),
                                     index=list(ACTIVITY_MULT.keys()).index(defs[4]) if defs[4] in ACTIVITY_MULT else 2)
            goal     = st.selectbox("Goal", ["Lose Weight Fast","Lose Weight Gradually","Maintain Weight","Gain Muscle","Bulk"],
                                     index=["Lose Weight Fast","Lose Weight Gradually","Maintain Weight","Gain Muscle","Bulk"].index(defs[5]) if defs[5] in ["Lose Weight Fast","Lose Weight Gradually","Maintain Weight","Gain Muscle","Bulk"] else 2)
        macro = st.selectbox("Macro Preset", list(MACRO_PRESETS.keys()),
                              index=list(MACRO_PRESETS.keys()).index(defs[6]) if defs[6] in MACRO_PRESETS else 0)
        saved = st.form_submit_button("💾 Save Profile")

    if saved:
        limit = save_profile(uname,age,height,weight,gender,activity,goal,macro)
        st.markdown(f'<div class="success-banner">✅ Saved! Daily target: <strong>{limit} kcal</strong> · Goal: <em>{goal}</em> · Preset: <em>{macro}</em></div>', unsafe_allow_html=True)

    profile = load_profile(uname)
    if profile:
        a,h,w,g,act,gl,lim,mp = profile
        st.markdown("---")
        st.markdown("### 📊 Current Stats")
        c1,c2,c3,c4 = st.columns(4)
        with c1: metric_card("Age",    a,   "years")
        with c2: metric_card("Height", h,   "cm")
        with c3: metric_card("Weight", w,   "kg")
        with c4: metric_card("Target", lim, "kcal/day")
        # BMI
        if h>0 and w>0:
            bmi = round(w/((h/100)**2),1)
            bmi_cat,bmi_col = ("Underweight","#3B82F6") if bmi<18.5 else \
                              ("Normal Weight","#22C55E") if bmi<25 else \
                              ("Overweight","#F59E0B") if bmi<30 else ("Obese","#EF4444")
            st.markdown(f'<div class="info-banner">📏 BMI: <strong style="color:{bmi_col}">{bmi} — {bmi_cat}</strong> &nbsp;|&nbsp; 🎯 {gl} &nbsp;|&nbsp; 🏃 {act} &nbsp;|&nbsp; 🥗 {mp}</div>', unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SIDEBAR NAVIGATION
# ─────────────────────────────────────────────
def render_sidebar():
    with st.sidebar:
        st.markdown('<p class="app-logo">🥗 CalorieAI</p>', unsafe_allow_html=True)
        st.markdown('<p class="app-sub">Smart Nutrition Tracker</p>', unsafe_allow_html=True)
        st.markdown("---")
        if st.session_state.get("logged_in"):
            uname = st.session_state["username"]
            st.markdown(f'<p style="color:#86EFAC;font-family:Poppins;font-size:0.9rem;font-weight:600;">👤 {uname}</p>', unsafe_allow_html=True)
            page = st.radio("Nav", [
                "🍽️ Daily Log",
                "📊 Nutrition Summary",
                "🎯 Goal Tracker",
                "🔍 Food Database",
                "📅 Weekly Report",
                "🧪 Diet Assessment",
                "👤 Profile",
            ], label_visibility="collapsed")
            st.markdown("<br/>", unsafe_allow_html=True)
            if st.button("🚪 Logout"):
                st.session_state.clear(); st.rerun()
            return page
        else:
            page = st.radio("", ["🔑 Login","✨ Sign Up"], label_visibility="collapsed")
            return page

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    init_db()
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False

    page = render_sidebar()

    if not st.session_state["logged_in"]:
        if "Login" in page:  page_login()
        else:                page_signup()
    else:
        if   "Daily Log"         in page: page_daily_log()
        elif "Nutrition Summary" in page: page_nutrition_summary()
        elif "Goal Tracker"      in page: page_goal_tracker()
        elif "Food Database"     in page: page_food_db()
        elif "Weekly Report"     in page: page_weekly_report()
        elif "Diet Assessment"   in page: page_diet_assessment()
        elif "Profile"           in page: page_profile()

if __name__ == "__main__":
    main()
