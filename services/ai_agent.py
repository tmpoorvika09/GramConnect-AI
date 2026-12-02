def analyze_complaint(category, title, description):

    text = f"{title} {description}".lower()

    urgent_words = [
        "electric shock",
        "live wire",
        "fire",
        "accident",
        "danger",
        "contaminated water",
        "open manhole",
        "collapse",
        "injury"
    ]

    high_words = [
        "broken",
        "blocked",
        "leak",
        "no water",
        "no electricity",
        "garbage",
        "pothole",
        "sewage",
        "street light"
    ]

    if any(word in text for word in urgent_words):
        priority = "Urgent"

    elif any(word in text for word in high_words):
        priority = "High"

    else:
        priority = "Medium"

    departments = {
        "Road": "Roads and Infrastructure",
        "Water Supply": "Water Supply Department",
        "Electricity": "Electrical Maintenance",
        "Drainage": "Drainage Department",
        "Sanitation": "Sanitation Department",
        "Waste Management": "Waste Management Department",
        "Public Facilities": "Public Works Department",
        "Other": "General Administration"
    }

    department = departments.get(
        category,
        "General Administration"
    )

    summary = (
        f"Complaint category: {category}. "
        f"Suggested priority: {priority}. "
        f"Suggested department: {department}. "
        "This recommendation must be checked by a Panchayat official."
    )

    return {
        "priority": priority,
        "department": department,
        "summary": summary
    }