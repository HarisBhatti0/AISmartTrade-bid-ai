from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Reference pricing data by category (base prices per unit)
# In production, this would come from a database or ML model
CATEGORY_BASE_PRICES = {
    "electronics": 5000,
    "clothing": 800,
    "fashion": 1200,
    "home": 2000,
    "kitchen": 1500,
    "food": 300,
    "beverages": 200,
    "sports": 1800,
    "fitness": 2200,
    "office": 600,
    "supplies": 400,
    "beauty": 700,
    "toys": 900,
    "automotive": 3500,
    "books": 500,
    "default": 1000
}

# Bulk discount tiers
BULK_DISCOUNT_TIERS = [
    {"min_qty": 1, "max_qty": 9, "discount": 0},
    {"min_qty": 10, "max_qty": 49, "discount": 0.10},  # 10% off
    {"min_qty": 50, "max_qty": 99, "discount": 0.20},  # 20% off
    {"min_qty": 100, "max_qty": 499, "discount": 0.30}, # 30% off
    {"min_qty": 500, "max_qty": float('inf'), "discount": 0.40} # 40% off
]

def get_category_base_price(category_name):
    """Get base price for a category"""
    if not category_name:
        return CATEGORY_BASE_PRICES["default"]
    
    category_lower = category_name.lower()
    
    for key, price in CATEGORY_BASE_PRICES.items():
        if key in category_lower:
            return price
    
    return CATEGORY_BASE_PRICES["default"]

def calculate_bulk_discount(quantity):
    """Calculate bulk discount based on quantity"""
    for tier in BULK_DISCOUNT_TIERS:
        if tier["min_qty"] <= quantity <= tier["max_qty"]:
            return tier["discount"]
    return 0

def calculate_market_price(category, quantity, suggested_price=None):
    """
    Calculate recommended price based on:
    - Category base price
    - Quantity (bulk discount)
    - Market trends (simulated)
    - Buyer's suggested price (if provided)
    """
    
    # Get base price for category
    base_price = get_category_base_price(category)
    
    # Calculate total before discount
    total_before_discount = base_price * quantity
    
    # Apply bulk discount
    discount_rate = calculate_bulk_discount(quantity)
    discounted_total = total_before_discount * (1 - discount_rate)
    
    # Unit price after discount
    unit_price = discounted_total / quantity
    
    # Add market adjustment (±15% based on simulated demand)
    # In production, this would use real market data
    market_multiplier = np.random.uniform(0.85, 1.15)
    market_adjusted_price = unit_price * market_multiplier
    
    # If buyer provided suggested price, blend it (30% weight to buyer's suggestion)
    if suggested_price and suggested_price > 0:
        buyer_unit_price = suggested_price / quantity
        final_unit_price = (market_adjusted_price * 0.7) + (buyer_unit_price * 0.3)
    else:
        final_unit_price = market_adjusted_price
    
    # Round to 2 decimal places
    final_unit_price = round(final_unit_price, 2)
    final_total = round(final_unit_price * quantity, 2)
    
    return {
        "recommended_unit_price": final_unit_price,
        "recommended_total": final_total,
        "base_price": base_price,
        "discount_applied": round(discount_rate * 100, 1),
        "market_multiplier": round(market_multiplier, 2),
        "price_range": {
            "min": round(final_unit_price * 0.9, 2),
            "max": round(final_unit_price * 1.2, 2)
        }
    }

def analyze_market_trends(category):
    """
    Analyze market trends for a category
    Returns demand level and confidence score
    """
    # Simulated market analysis
    # In production, this would analyze actual sales data
    
    demand_levels = ["low", "medium", "high", "very_high"]
    weights = [0.1, 0.3, 0.4, 0.2]  # Probabilities
    
    demand = np.random.choice(demand_levels, p=weights)
    
    confidence_scores = {
        "low": 0.6,
        "medium": 0.75,
        "high": 0.85,
        "very_high": 0.9
    }
    
    return {
        "demand_level": demand,
        "confidence": confidence_scores[demand],
        "trend": "stable" if demand in ["medium", "high"] else "volatile"
    }

@app.route('/suggest-price', methods=['POST'])
def suggest_price():
    """
    AI endpoint to suggest price for a bid request
    Expected JSON:
    {
        "category": "electronics",
        "category_id": "optional",
        "quantity": 50,
        "suggested_price": 250000,  // optional - buyer's suggested total
        "product_name": "optional"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        category = data.get("category", "")
        quantity = data.get("quantity", 1)
        suggested_price = data.get("suggested_price")
        
        # Validate inputs
        if quantity < 1:
            return jsonify({"error": "Quantity must be at least 1"}), 400
        
        # Calculate recommended price
        price_recommendation = calculate_market_price(
            category=category,
            quantity=quantity,
            suggested_price=suggested_price
        )
        
        # Get market trends
        market_trends = analyze_market_trends(category)
        
        # Calculate savings compared to retail
        retail_price = price_recommendation["base_price"] * quantity
        savings = retail_price - price_recommendation["recommended_total"]
        savings_percentage = round((savings / retail_price) * 100, 1)
        
        # Prepare response
        response = {
            "success": True,
            "recommendation": {
                "unit_price": price_recommendation["recommended_unit_price"],
                "total_price": price_recommendation["recommended_total"],
                "price_range": price_recommendation["price_range"],
                "currency": "PKR"
            },
            "breakdown": {
                "base_price_per_unit": price_recommendation["base_price"],
                "bulk_discount": f"{price_recommendation['discount_applied']}%",
                "quantity": quantity
            },
            "market_insights": {
                "demand_level": market_trends["demand_level"],
                "confidence": market_trends["confidence"],
                "trend": market_trends["trend"],
                "estimated_savings": round(savings, 2),
                "savings_percentage": savings_percentage
            },
            "message": get_recommendation_message(
                price_recommendation["recommended_unit_price"],
                market_trends["demand_level"],
                savings_percentage
            )
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"AI Price Suggestion Error: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "recommendation": {
                "unit_price": 0,
                "total_price": 0,
                "price_range": {"min": 0, "max": 0}
            }
        }), 500

def get_recommendation_message(unit_price, demand_level, savings):
    """Generate a human-readable recommendation message"""
    
    if savings > 30:
        savings_msg = "Excellent savings opportunity!"
    elif savings > 15:
        savings_msg = "Good value for bulk purchase."
    else:
        savings_msg = "Competitive market price."
    
    demand_msgs = {
        "low": "Low demand - great time to negotiate.",
        "medium": "Stable demand - fair pricing expected.",
        "high": "High demand - prices may rise soon.",
        "very_high": "Very high demand - act quickly!"
    }
    
    demand_msg = demand_msgs.get(demand_level, "")
    
    return f"Recommended price: Rs {unit_price}/unit. {savings_msg} {demand_msg}"

@app.route('/market-trends', methods=['GET'])
def get_market_trends():
    """Get market trends for all categories"""
    try:
        trends = {}
        for category in CATEGORY_BASE_PRICES.keys():
            if category != "default":
                trends[category] = analyze_market_trends(category)
        
        return jsonify({
            "success": True,
            "trends": trends,
            "updated_at": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "bid_ai",
        "timestamp": datetime.now().isoformat()
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5002))
    app.run(host="0.0.0.0", port=port, debug=False)