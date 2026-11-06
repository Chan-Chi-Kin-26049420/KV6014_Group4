import { apiRequest } from "./api.js";

// Read

export async function getNotifications() {

  return apiRequest("/users/me/notifications");

}

export async function getNotificationPreferences() {

  return apiRequest("/users/me/notifications/preferences");

}

// Update

export async function updateNotificationPreference(notificationType, enabled) {

  return apiRequest("/users/me/notifications/preferences", {
    method: "PUT",
    body: { preferences: [{ notification_type: notificationType, enabled }] }
  });

}

export async function markNotificationsRead(notificationIds) {

  return apiRequest("/users/me/notifications/read", { method: "POST", body: { notification_ids: notificationIds } });

}
