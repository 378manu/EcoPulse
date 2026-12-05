/**
 * Personal Environmental Profile service (Feature 2).
 * Stores NO sensitive fields in localStorage (profile UUID only).
 */

import { api } from '@/api/client'

const API_PREFIX = '/api/v1'
export const PROFILE_STORAGE_KEY = 'ecopulse_profile_id'

export const PRIVACY_NOTICE =
  'Your profile is optional. Basic preferences help tailor general environmental guidance. Health-related information is optional and sensitive. It is never used to diagnose conditions or predict illness. You can delete your profile at any time.'

export function getStoredProfileId() {
  if (typeof window === 'undefined' || typeof window.localStorage === 'undefined') {
    return null
  }
  try {
    const val = window.localStorage.getItem(PROFILE_STORAGE_KEY)
    return val && val.trim() ? val.trim() : null
  } catch {
    return null
  }
}

export function setStoredProfileId(profileId) {
  if (typeof window === 'undefined' || typeof window.localStorage === 'undefined') {
    return
  }
  try {
    if (profileId) {
      window.localStorage.setItem(PROFILE_STORAGE_KEY, String(profileId))
    } else {
      window.localStorage.removeItem(PROFILE_STORAGE_KEY)
    }
  } catch {
    // Ignore storage quota / sandbox restrictions cleanly
  }
}

export function clearStoredProfileId() {
  setStoredProfileId(null)
}

export async function createProfile(payload, { signal } = {}) {
  const { data } = await api.post(`${API_PREFIX}/profile`, payload, { signal })
  return data?.data ?? null
}

export async function getProfile(profileId, { includeSensitive = false, signal } = {}) {
  if (!profileId) return null
  const { data } = await api.get(`${API_PREFIX}/profile/${profileId}`, {
    params: includeSensitive ? { include_sensitive: true } : undefined,
    signal,
  })
  return data?.data ?? null
}

export async function updateProfile(profileId, payload, { signal } = {}) {
  const { data } = await api.put(`${API_PREFIX}/profile/${profileId}`, payload, { signal })
  return data?.data ?? null
}

export async function deleteProfile(profileId, { signal } = {}) {
  const { data } = await api.delete(`${API_PREFIX}/profile/${profileId}`, { signal })
  return data
}
