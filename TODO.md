# DSATM College Canteen Web App - Feature Update

## Active Tasks
- [x] Security: Remove exposed admin credentials from login page
- [x] Security: Implement password hashing
- [x] Feature: Lecturer delivery option with block/room number
- [x] Database: Add delivery_type and delivery_location columns to orders table
- [x] Update payment/bill/download routes to save delivery info
- [x] Update templates with delivery UI

## New Feature: Feedback & Ratings
- [x] Step 1: Add feedback table in init_db and migrate_db
- [x] Step 2: Add /feedback/<order_id> route in app.py
- [x] Step 3: Add /admin/feedbacks route in app.py
- [x] Step 4: Update orders route to fetch feedback status
- [x] Step 5: Create templates/feedback.html
- [x] Step 6: Update templates/orders.html with feedback buttons
- [x] Step 7: Update templates/admin.html with feedback stats and table
- [x] Step 8: Update static/css/style.css with star rating and feedback styles
- [x] Step 9: Update static/js/app.js with star rating interactivity
- [x] Step 10: Test and validate

