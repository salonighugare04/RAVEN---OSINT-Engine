import { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'

interface Props {
    children: ReactNode
}

export const ProtectedRoute: React.FC<Props> = ({ children }) => {
    const token = localStorage.getItem('auth_token')

    if (!token) {
        return <Navigate to="/login" replace />
    }

    return <>{children}</>
}