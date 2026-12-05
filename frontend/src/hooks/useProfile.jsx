import { useState, useEffect, useCallback } from 'react'
import { ProfileContext } from '@/hooks/profileContext'
import {
  clearStoredProfileId,
  createProfile as apiCreateProfile,
  deleteProfile as apiDeleteProfile,
  getProfile as apiGetProfile,
  getStoredProfileId,
  setStoredProfileId,
  updateProfile as apiUpdateProfile,
} from '@/lib/profileService'

export function ProfileProvider({ children }) {
  const [profileId, setProfileId] = useState(() => getStoredProfileId())
  const [fetchState, setFetchState] = useState({ id: null, profile: null, error: null })
  const [reloadTick, setReloadTick] = useState(0)

  const activeKey = profileId ? `${profileId}#${reloadTick}` : null
  const loading = Boolean(activeKey) && fetchState.id !== activeKey
  const profile = activeKey && fetchState.id === activeKey ? fetchState.profile : null
  const error = activeKey && fetchState.id === activeKey ? fetchState.error : null

  const refreshProfile = useCallback(
    async (idOverride = null, { includeSensitive = false } = {}) => {
      const targetId = idOverride ?? getStoredProfileId()
      if (!targetId) {
        setProfileId(null)
        setFetchState({ id: null, profile: null, error: null })
        return null
      }
      if (includeSensitive) {
        return apiGetProfile(targetId, { includeSensitive: true })
      }
      setReloadTick((t) => t + 1)
      return profile
    },
    [profile]
  )

  useEffect(() => {
    if (!profileId || !activeKey) return
    const controller = new AbortController()
    let active = true
    apiGetProfile(profileId, { signal: controller.signal })
      .then((data) => {
        if (!active) return
        setFetchState({ id: activeKey, profile: data, error: null })
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        if (err?.response?.status === 404) {
          clearStoredProfileId()
          setProfileId(null)
          setFetchState({ id: null, profile: null, error: null })
        } else {
          setFetchState({
            id: activeKey,
            profile: null,
            error: err?.response?.data?.error || err?.message || 'Unable to load optional profile.',
          })
        }
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [profileId, activeKey])

  const saveProfile = useCallback(
    async (payload) => {
      const created = await apiCreateProfile(payload)
      if (created?.id) {
        const nextKey = `${created.id}#${reloadTick}`
        setStoredProfileId(created.id)
        setProfileId(created.id)
        setFetchState({ id: nextKey, profile: created, error: null })
      }
      return created
    },
    [reloadTick]
  )

  const editProfile = useCallback(
    async (payload) => {
      const targetId = profileId || getStoredProfileId()
      if (!targetId) {
        return saveProfile(payload)
      }
      const updated = await apiUpdateProfile(targetId, payload)
      setFetchState({ id: activeKey, profile: updated, error: null })
      return updated
    },
    [profileId, activeKey, saveProfile]
  )

  const loadSensitiveForEdit = useCallback(async () => {
    const targetId = profileId || getStoredProfileId()
    if (!targetId) return null
    return apiGetProfile(targetId, { includeSensitive: true })
  }, [profileId])

  const removeProfile = useCallback(async () => {
    const targetId = profileId || getStoredProfileId()
    if (targetId) {
      await apiDeleteProfile(targetId)
    }
    clearStoredProfileId()
    setProfileId(null)
    setFetchState({ id: null, profile: null, error: null })
  }, [profileId])

  return (
    <ProfileContext.Provider
      value={{
        profileId,
        profile,
        loading,
        error,
        refreshProfile,
        saveProfile,
        editProfile,
        loadSensitiveForEdit,
        removeProfile,
      }}
    >
      {children}
    </ProfileContext.Provider>
  )
}

export default ProfileProvider
