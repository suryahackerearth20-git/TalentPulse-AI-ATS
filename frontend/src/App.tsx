import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { DashboardLayout } from './layouts/DashboardLayout'
import { LandingPage } from './pages/LandingPage'
import { LoginPage } from './pages/LoginPage'
import { RegisterPage } from './pages/RegisterPage'
import { AdminDashboard } from './pages/AdminDashboard'
import { RecruiterDashboard } from './pages/RecruiterDashboard'
import { CandidateDashboard } from './pages/CandidateDashboard'
import { JobsPage } from './pages/JobsPage'
import { CreateJobPage } from './pages/CreateJobPage'
import { JobDetailsPage } from './pages/JobDetailsPage'
import { ResumeUploadPage } from './pages/ResumeUploadPage'
import { ResumeResultsPage } from './pages/ResumeResultsPage'
import { CandidatesPage } from './pages/CandidatesPage'
import { CandidateProfilePage } from './pages/CandidateProfilePage'
import { AIRankingPage } from './pages/AIRankingPage'
import { PipelinePage } from './pages/PipelinePage'
import { InterviewsPage } from './pages/InterviewsPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { NotificationsPage } from './pages/NotificationsPage'
import { SettingsPage } from './pages/SettingsPage'

const ProtectedRoute: React.FC<{
  children: React.ReactNode
  roles?: Array<'super_admin' | 'recruiter' | 'candidate'>
}> = ({ children, roles }) => {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#050814] text-sm text-slate-400">
        Loading workspace...
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role)) {
    const fallback =
      user.role === 'super_admin' ? '/admin' : user.role === 'recruiter' ? '/dashboard' : '/candidate'
    return <Navigate to={fallback} replace />
  }
  return <>{children}</>
}

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Authenticated workspace routes */}
            <Route
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route
                path="/admin"
                element={
                  <ProtectedRoute roles={['super_admin']}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute roles={['recruiter', 'super_admin']}>
                    <RecruiterDashboard />
                  </ProtectedRoute>
                }
              />
              <Route path="/candidate" element={<CandidateDashboard />} />
              <Route path="/jobs" element={<JobsPage />} />
              <Route
                path="/jobs/new"
                element={
                  <ProtectedRoute roles={['recruiter', 'super_admin']}>
                    <CreateJobPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/jobs/:id" element={<JobDetailsPage />} />
              <Route path="/resumes/upload" element={<ResumeUploadPage />} />
              <Route path="/resumes" element={<ResumeResultsPage />} />
              <Route
                path="/candidates"
                element={
                  <ProtectedRoute roles={['recruiter', 'super_admin']}>
                    <CandidatesPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/candidates/:id" element={<CandidateProfilePage />} />
              <Route
                path="/ranking"
                element={
                  <ProtectedRoute roles={['recruiter', 'super_admin']}>
                    <AIRankingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/pipeline"
                element={
                  <ProtectedRoute roles={['recruiter', 'super_admin']}>
                    <PipelinePage />
                  </ProtectedRoute>
                }
              />
              <Route path="/interviews" element={<InterviewsPage />} />
              <Route
                path="/analytics"
                element={
                  <ProtectedRoute roles={['recruiter', 'super_admin']}>
                    <AnalyticsPage />
                  </ProtectedRoute>
                }
              />
              <Route path="/notifications" element={<NotificationsPage />} />
              <Route path="/settings" element={<SettingsPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  )
}

export default App
