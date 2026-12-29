import React, { createContext, useContext, useEffect, useState } from 'react'
import { api } from '../services/api'

export interface AuthUser {
  id: number
  email: string
  full_name: string
  phone?: string
  role: 'super_admin' | 'recruiter' | 'candidate'
  organization_id?: number
  organization_name?: string
  candidate_id?: number
  recruiter_id?: number
}

interface AuthContextType {
  user: AuthUser | null
  loading: boolean
  login: (email: string, password: string) => Promise<AuthUser>
  register: (payload: {
    email: string
    password: string
    full_name: string
    role: 'candidate' | 'recruiter'
    organization_name?: string
  }) => Promise<AuthUser>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | null>(null)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(() => {
    const raw = localStorage.getItem('ats_user')
    return raw ? JSON.parse(raw) : null
  })
  const [loading, setLoading] = useState(true)

  const refreshUser = async () => {
    const token = localStorage.getItem('ats_access_token')
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const { data } = await api.get('/auth/me')
      setUser(data)
      localStorage.setItem('ats_user', JSON.stringify(data))
    } catch {
      localStorage.removeItem('ats_access_token')
      localStorage.removeItem('ats_user')
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refreshUser()
  }, [])

  const login = async (email: string, password: string): Promise<AuthUser> => {
    const { data } = await api.post('/auth/login', { email, password })
    localStorage.setItem('ats_access_token', data.access_token)
    localStorage.setItem('ats_user', JSON.stringify(data.user))
    setUser(data.user)
    return data.user
  }

  const register = async (payload: {
    email: string
    password: string
    full_name: string
    role: 'candidate' | 'recruiter'
    organization_name?: string
  }): Promise<AuthUser> => {
    const { data } = await api.post('/auth/register', payload)
    localStorage.setItem('ats_access_token', data.access_token)
    localStorage.setItem('ats_user', JSON.stringify(data.user))
    setUser(data.user)
    return data.user
  }

  const logout = () => {
    localStorage.removeItem('ats_access_token')
    localStorage.removeItem('ats_user')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
