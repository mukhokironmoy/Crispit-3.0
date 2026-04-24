# Crispit Web Application - Development Guidelines

## 1. Project Overview
The goal is to build the web interface for **Crispit**, an application designed to manage AI prompts and subscriptions (integrating with its corresponding Telegram bot). 
The current phase focuses on building a pixel-perfect, static frontend with a fully functional backend implementation *only* for user authentication (Registration and Login).

**CRITICAL REFERENCE:** A PNG image export of the Figma design is included in the codebase. You must actively analyze and use this image as your absolute source of truth for all layout, spacing, sizing, color matching, and UI elements. (given as crispit figma.png in root directory)

## 2. Tech Stack
* **Backend:** Python with Flask
* **Database:** SQLite (via Flask-SQLAlchemy)
* **Authentication:** Flask-Login (or Flask-Security)
* **Frontend:** HTML5, basic CSS, plain JavaScript
* **Styling Framework:** Bootstrap 5 (for grid, cards, modals, and basic components, heavily customized to match the provided design image)

## 3. Design & Theme Guidelines (Reference Attached PNG)
* **Visual Source of Truth:** Rely completely on the attached PNG file in the repository to replicate the UI. Do not invent styles that contradict the image.
* **Overall Aesthetic:** Clean, modern, SaaS-style interface. High contrast, generous whitespace, and rounded corners on cards and buttons as seen in the mockup.
* **Color Palette (Extract from PNG):**
    * **Primary Accent:** Vibrant Indigo/Purple (used for primary CTA buttons like "Log In", "Create Account", and active states).
    * **Backgrounds:** Off-white/light gray for dashboard backgrounds, stark white for content cards and forms to create elevation.
    * **Text:** Dark navy/charcoal for primary text, muted gray for secondary text/labels.
    * **Dark Section:** The bottom of the landing page uses a deep, dark navy/purple gradient background with white text.
* **Typography:** Modern sans-serif font (e.g., Inter, Roboto, or standard system sans-serif). Use varied font weights (bold for headings, regular for body) exactly as depicted in the design.

## 4. Navigation Flow
* **Landing Page** -> User clicks "Login" -> **Login Page**
* **Landing Page** -> User clicks "Sign Up" -> **Registration Page**
* **Registration Page** -> Successfully creates account -> Redirects to **Dashboard**
* **Login Page** -> Successfully authenticates -> Redirects to **Dashboard**
* **Dashboard** -> Sidebar links to -> **Prompt Management** & **Subscription Management**

## 5. Database Schema & Seeding
Implement a `User` model using Flask-SQLAlchemy with the following fields (derived from the registration form and dashboard needs):
* `id` (Primary Key)
* `name` (String)
* `email` (String, Unique)
* `password_hash` (String)

**Database Seeding Instructions:**
On application startup, check if the database is empty. If so, seed it with the following three test users (ensure passwords are hashed using Werkzeug's `generate_password_hash`):
1.  **Email:** user1@test.com | **Name:** User One | **Password:** password1
2.  **Email:** user2@test.com | **Name:** User Two | **Password:** password2
3.  **Email:** user3@test.com | **Name:** User Three | **Password:** password3

## 6. Authentication Implementation (Fully Functional)
* Use `Flask-Login` to manage user sessions.
* **Registration:** The `/register` route must capture `Name`, `Email`, and `Password`. It should hash the password, save the user to the database, log them in, and redirect to the Dashboard.
* **Login:** The `/login` route must verify the email and password against the database. On success, log the user in and redirect to the Dashboard.
* **Protection:** All routes except the Landing Page, Login, and Registration must be protected with `@login_required`.
* **Logout:** Provide a `/logout` route that clears the session and redirects to the Landing Page.

## 7. Page-by-Page Implementation Guide (Frontend Static)

### A. Landing Page (`/`)
* **Status:** Public, Static.
* **Structure:** Exactly as shown in the leftmost panel of the PNG.
    * **Navbar:** Logo (left), links, "Login" and "Sign Up" buttons (right).
    * **Hero Section:** Headline ("Crispit — Your Daily Dose of Clarity"), subheadline, and two CTA buttons ("Go to Web App", "Bot on Telegram"). Include the dark graphic/video player placeholder on the right.
    * **Features Section:** "Watch Less. Know More." Grid of features (Powerful Features, Who Is It For, How It Works) using Bootstrap grid.
    * **Dark Footer/Bottom Section:** "Not Just Another AI Tool" with checkmarks and final CTA.

### B. Registration Page (`/register`)
* **Status:** Public, Fully Functional.
* **Structure:** Match the second panel from the left in the PNG.
    * Minimalist layout with a centered white card on a light background.
    * Header: "Join Crispit".
    * Form Fields: Name, Email, Password.
    * Submit Button: "Create Account" (Primary color).
    * Link: "Already have an account? Log In".

### C. Login Page (`/login`)
* **Status:** Public, Fully Functional.
* **Structure:** Match the panel below the registration screen in the PNG.
    * Centered card matching the registration layout.
    * Header: "Welcome back".
    * Form Fields: Email, Password.
    * Submit Button: "Log in to account" (Primary color).
    * Alternative Login: Static buttons for "Google" and "Apple" (non-functional for now).

### D. Dashboard (`/dashboard`)
* **Status:** Protected (`@login_required`), Static content.
* **Structure:** Match the center-right panel in the PNG.
    * **Sidebar Navigation:** Links for Dashboard, Prompts, Subscriptions, Profile, Settings. (Highlight "Dashboard" as active).
    * **Top Bar:** Search bar, User profile icon/dropdown (showing the logged-in user's name).
    * **Main Content Area (4 Cards):**
        1.  *My Custom Prompts:* Shows a static count and an "Add New" button.
        2.  *My Subscriptions:* Shows a static count and an "Add New" button.
        3.  *Telegram Bot / Daily Email:* Status indicator.
        4.  *Account Settings:* Brief static summary of user info.

### E. Prompt Management (`/prompts`)
* **Status:** Protected (`@login_required`), Static content.
* **Structure:** Match the top-right panel in the PNG.
    * Maintain the Sidebar and Top Bar.
    * **Content:** A table listing static dummy prompts (e.g., Prompt Name, Platform, Status, Action buttons).
    * **Slide-out Panel / Modal:** A static form for "Add New Prompt" (Platform dropdown, Prompt Name, Action/Goal).

### F. Subscription Management (`/subscriptions`)
* **Status:** Protected (`@login_required`), Static content.
* **Structure:** Match the bottom-right panel in the PNG.
    * Maintain the Sidebar and Top Bar.
    * **Content:** A table listing static dummy subscriptions (Channel Name, Frequency, Status, Actions).
    * **Slide-out Panel / Modal:** A static form for "Add Subscription" (Channel URL, Frequency, Notification preferences).