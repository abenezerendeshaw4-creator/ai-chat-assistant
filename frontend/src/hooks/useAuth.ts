import { useCallback, useEffect, useState } from 'react'
import { api, tokenStore } from '../lib/api'

export function useAuth() {
  const [email, setEmail] = useState<string | null>(null)
  const [checking, setChecking] = useState(() => tokenStore.get() !== null)

  useEffect(() => {
    if (!tokenStore.get()) return
    api
      .me()
      .then((u) => setEmail(u.email))
      .catch(() => tokenStore.set(null))
      .finally(() => setChecking(false))
  }, [])

  const login = useCallback(async (userEmail: string, password: string, register: boolean) => {
    if (register) await api.register(userEmail, password)
    const { access_token } = await api.login(userEmail, password)
    tokenStore.set(access_token)
    setEmail(userEmail.toLowerCase())
  }, [])

  const logout = useCallback(() => {
    tokenStore.set(null)
    setEmail(null)
  }, [])

  return { email, checking, login, logout }
}
