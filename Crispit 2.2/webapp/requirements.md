# Crispit Web Application Requirements Document

This document outlines the Functional and Non-Functional Requirements for the Crispit Web Application, based on the provided project guidelines and Figma designs.

## 1. Functional Requirements

Functional requirements define the specific behaviors, features, and capabilities the system must possess.

### 1.1 Authentication & Authorization
* **User Registration:** Users must be able to create an account by providing a Name, Email, and Password. Upon successful registration, the system must automatically log the user in and redirect them to the Dashboard.
* **User Login:** Users must be able to authenticate using their Email and Password. Successful authentication redirects the user to the Dashboard.
* **User Logout:** Authenticated users must be able to securely log out, which clears their session and redirects them to the Landing Page.
* **Route Protection:** All application routes (Dashboard, Prompts, Subscriptions) must be securely protected and accessible only to authenticated users (`@login_required`). The Landing, Login, and Registration pages remain publicly accessible.

### 1.2 Data Management & Database
* **User Schema:** The system must maintain a `User` entity containing the following fields: `id` (Primary Key), `name`, `email` (Unique), and `password_hash`.
* **Database Seeding:** On application startup, if the database contains no users, the system must automatically seed three predefined test users (with securely hashed passwords).

### 1.3 Page & Navigation Features
* **Navigation Flow:**
  * Public Landing page routes users to Login or Sign Up.
  * Protected dashboard routes users to Prompt and Subscription management via a sidebar.
* **Landing Page:** 
  * Display a Hero section with a headline, subheadline, CTA buttons, and a media placeholder.
  * Display a Features grid ("Watch Less. Know More.").
  * Display a dark stylized footer section ("Not Just Another AI Tool").
* **Dashboard (Protected):**
  * Display a sidebar navigation menu highlighting the current active page.
  * Display a top bar containing a search input and a user profile dropdown indicating the logged-in user's name.
  * Display summary cards with "Add New" CTAs for: Custom Prompts, Subscriptions, Telegram Bot status, and Account Settings.
* **Prompt Management (Protected):**
  * Display a table listing dummy custom prompts (Platform, Name, Status, Actions).
  * Provide a slide-out panel or modal containing a form to add a new prompt (Platform dropdown, Prompt Name, Action/Goal).
* **Subscription Management (Protected):**
  * Display a table listing dummy subscriptions (Channel URL, Frequency, Status, Actions).
  * Provide a slide-out panel or modal containing a form to add a new subscription (Channel URL, Frequency, Notification preferences).

## 2. Non-Functional Requirements

Non-functional requirements specify the criteria that judge the operation of the system, rather than specific behaviors.

### 2.1 UI/UX & Design Precision
* **Visual Fidelity:** The frontend must be a pixel-perfect implementation of the provided Figma export (`crispit figma.png`). No visual elements should contradict the reference image.
* **Aesthetics:** The interface must follow a clean, modern SaaS aesthetic characterized by high contrast, generous whitespace, and rounded interactive elements (cards, buttons).
* **Color Palette:**
  * **Primary Action:** Vibrant Indigo/Purple for CTA buttons and active states.
  * **Backgrounds:** Off-white/light gray for application areas, stark white for elevated cards.
  * **Typography:** Dark navy/charcoal for primary text, muted gray for secondary text elements.
  * **Accent Sections:** Deep dark navy/purple gradient with white text for the landing page footer.
* **Typography:** Utilize a modern sans-serif font (e.g., Inter, Roboto) with font weights (bold, regular) strictly matching the Figma definitions.

### 2.2 Technology Stack
* **Backend Framework:** Python 3 utilizing the Flask web framework.
* **Database Engine:** SQLite accessed via the Flask-SQLAlchemy lightweight ORM.
* **Session Management:** Flask-Login for secure session handling.
* **Frontend:** HTML5, vanilla CSS3, and vanilla JavaScript.
* **Styling Framework:** Bootstrap 5 for foundational grid layouts, modals, and cards, structurally customized to override default themes to match the proprietary design guidelines.

### 2.3 Security
* **Password Cryptography:** User passwords must never be stored in plain text. They must be securely hashed utilizing Werkzeug's `generate_password_hash` utility before database insertion.
* **Access Control:** Unauthenticated users attempting to access protected routes must be smoothly intercepted and safely redirected to the login interface.

### 2.4 Interactivity & Static State
* **Static Content Phase:** In the current development phase, dynamic data management for Prompts and Subscriptions (tables and modals) is mocked with static structural dummy data.
* **Mock Buttons:** Alternate login methods (e.g., Google, Apple on the login page) should be visually implemented but remain non-functional.
