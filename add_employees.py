from firebase_auth import db

employees = {
    "776133411626": {
        "name": "Devayani Ayyanar",
        "email": "devayaniayyanar05@gmail.com",
        "password": "Deva192005"
    },
    "1036659655189": {
        "name": "Devasri Ayyanar",
        "email": "devasriayyanar05@gmail.com",
        "password": "Sri@192005"
    }
}

db.child("employees").set(employees)

print("✅ Employees added successfully!")