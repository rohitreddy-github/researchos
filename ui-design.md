# ui-design.md

# ResearchOS UI/UX Design Guide

Version: 1.0

---

# Design Philosophy

ResearchOS should feel like a premium SaaS application.

Inspired by

* Notion
* Perplexity
* Linear
* GitHub
* Vercel

Design Principles

* Clean
* Minimal
* Fast
* Modern
* Responsive
* Accessible

Primary Theme

* Light Mode
* Dark Mode

---

# Color Palette

Primary

* Blue (#2563EB)

Success

* Green (#22C55E)

Warning

* Orange (#F59E0B)

Danger

* Red (#EF4444)

Background

* White / Zinc-950

Cards

* Zinc-100 / Zinc-900

---

# Typography

Font

* Inter

Headings

* Bold

Body

* Regular

Code

* JetBrains Mono

---

# Global Layout

```text
┌────────────────────────────────────────────┐
│ Sidebar │        Top Navbar                │
├─────────┼──────────────────────────────────┤
│         │                                  │
│         │         Main Content             │
│         │                                  │
│         │                                  │
└─────────┴──────────────────────────────────┘
```

---

# Sidebar

Sections

* Dashboard
* Library
* Search
* AI Assistant
* Compare Papers
* Literature Review
* Research Intelligence
* Workspace
* Analytics
* Settings

Bottom

* User Profile
* Theme Toggle
* Logout

---

# Top Navigation

Contains

* Global Search
* Upload Button
* Notifications
* AI Status
* Profile Menu

---

# Dashboard

Cards

* Papers Uploaded
* AI Queries
* Collections
* Literature Reviews
* Research Projects

Charts

* Reading Activity
* Topic Distribution
* Upload Timeline
* AI Usage

Recent Activity

* Recent Papers
* Recent Chats
* Recent Reviews

---

# Paper Library

Layout

```text
+ Upload Paper

------------------------------------------------

Search Bar

Filters

------------------------------------------------

Paper Card

Paper Card

Paper Card
```

Paper Card

* Title
* Authors
* Year
* Tags
* Processing Status
* Open
* Delete
* Favorite

---

# Upload Dialog

Features

* Drag & Drop
* Browse Files
* Upload Progress
* Processing Status
* Error Messages

---

# Paper Details

Tabs

* Overview
* Summary
* AI Chat
* Knowledge
* Notes
* References

Sidebar

* Metadata
* Authors
* DOI
* Keywords

---

# Semantic Search

Layout

Search Bar

↓

Filters

↓

Results

Each Result

* Title
* Matching Snippet
* Similarity Score
* Open Paper

---

# AI Assistant

Chat Layout

```text
Question

↓

Streaming Response

↓

Citation Cards

↓

Suggested Questions
```

Features

* Markdown
* Code Blocks
* Copy
* Regenerate
* Sources Panel

---

# Multi-Paper Comparison

Step 1

Select Papers

↓

Step 2

Generate Comparison

↓

Step 3

Comparison Table

Sections

* Objectives
* Methods
* Datasets
* Results
* Limitations

Export

* PDF
* Markdown

---

# Literature Review

Workflow

Choose

* Topic

or

* Papers

↓

Generate

↓

Editable Document

↓

Export

Sidebar

* Citations
* References

---

# Research Intelligence

Dashboard Cards

* Trending Topics
* Emerging Topics
* Research Gaps
* Contradictions
* Dataset Analysis
* Method Analysis

Clicking a card opens a detailed report with supporting evidence.

---

# Workspace

Projects

↓

Notes

↓

Bookmarks

↓

Reading Lists

Markdown Editor

Supports

* Tables
* Images
* Code
* Equations

---

# Analytics

Charts

* Reading Time
* Uploads
* AI Usage
* Search History
* Research Interests

---

# Settings

Sections

* Profile
* Password
* Theme
* AI Preferences
* API Keys
* Storage Usage

---

# Empty States

Examples

Library

"No papers uploaded yet."

Search

"No matching papers found."

Workspace

"Create your first research project."

Each empty state should include a clear call-to-action.

---

# Loading States

Use Skeleton Loaders for

* Cards
* Tables
* Chat
* Search Results
* Dashboard

Never show blank screens.

---

# Notifications

Use toast notifications.

Examples

* Upload Successful
* Paper Indexed
* Review Generated
* AI Response Failed

---

# Responsive Design

Desktop

Full sidebar

Tablet

Collapsed sidebar

Mobile

Drawer navigation

All pages must remain usable on smaller screens.

---

# Accessibility

* Keyboard navigation
* Focus indicators
* ARIA labels
* High color contrast
* Screen reader support

---

# Animations

Use subtle animations only.

Examples

* Fade in cards
* Smooth page transitions
* Progress indicators
* Hover effects

Avoid excessive motion.

---

# Reusable Components

* Button
* Card
* Modal
* Dialog
* Drawer
* Input
* Search Bar
* Data Table
* Badge
* Tabs
* Skeleton
* Toast
* Pagination
* File Upload
* Markdown Viewer
* Chart Container

---

# UI Success Criteria

A successful UI should:

* Feel modern and intuitive.
* Minimize clicks for common tasks.
* Provide clear feedback for every action.
* Maintain consistency across all pages.
* Prioritize readability for research content.
* Support both light and dark themes.
* Deliver a polished experience suitable for a production SaaS application.
