// DOM utility functions
export const $ = (selector, root = document) => 
    root.querySelector(selector);

// Declare three standard elements for mobile application
export const screenElement = $("#screen");
export const tabbarElement = $("#tabbar");
export const toastElement = $("#toast");
