# Shelf-Sense

## Project overview

ShelfSense is an AI-powered retail shelf intelligence and inventory monitoring system designed to automate the process of monitoring product availability and organizing retail shelves using computer vision.

## Problem statement

In traditional retail environments, store employees manually inspect shelves to identify out-of-stock products, misplaced items, and inventory shortages. This process can be time-consuming, inefficient, and prone to human error.

## Proposed system

The proposed system utilizes YOLO (You Only Look Once), a deep learning-based object detection model, to identify and locate predefined products from images and videos of retail shelves.

By analyzing captured shelf images, the system:

- Detects individual products.
- Counts their quantities.
- Identifies empty shelf spaces.
- Recognizes misplaced products based on predefined shelf arrangements.

## Application and functionality

The application consists of a web-based dashboard that allows retailers to:

- Upload shelf images.
- Manage product information.
- View detection results.
- Monitor shelf conditions.

The backend processes uploaded images using a trained YOLO model and stores the analysis results in a database.

The system also provides inventory insights, low-stock notifications, visual analytics, and historical detection reports to help retailers make informed inventory management decisions.

## Objectives

ShelfSense aims to reduce manual shelf inspection efforts, improve product availability monitoring, and support efficient retail operations.

## Future scope

The system is designed with scalability in mind, allowing future integration of:

- Real-time camera monitoring.
- Multiple store management.
- Advanced inventory prediction capabilities.

## Keywords

Computer Vision, YOLO, Deep Learning, Object Detection, OpenCV, Retail Inventory Management, Artificial Intelligence.
