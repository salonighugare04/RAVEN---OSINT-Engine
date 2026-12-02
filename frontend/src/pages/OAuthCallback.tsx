import { useEffect } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'

const OAuthCallback: React.FC = () => {
    const navigate = useNavigate()
    const [searchParams] = useSearchParams()

    useEffect(() => {
        const handleCallback = async () => {
            try {
                const token = searchParams.get('token')
                const redirect = searchParams.get('redirect') || '/dashboard'

                if (!token) {
                    console.error('❌ No token received')
                    navigate('/login?error=No token received')
                    return
                }

                console.log('✅ Token received:', token.substring(0, 20) + '...')

                // Store token
                localStorage.setItem('auth_token', token)

                // Fetch user info
                const response = await fetch('http://localhost:8000/auth/me', {
                    headers: {
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    }
                })

                if (!response.ok) {
                    throw new Error('Failed to fetch user info')
                }

                const user = await response.json()
                console.log('✅ User fetched:', user)

                localStorage.setItem('user', JSON.stringify(user))

                // Redirect to dashboard
                navigate(redirect)
            } catch (error) {
                console.error('❌ OAuth callback error:', error)
                navigate('/login?error=OAuth callback failed')
            }
        }

        handleCallback()
    }, [searchParams, navigate])

    return (
        <div style={styles.container}>
            <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                style={styles.spinner}
            />
            <p style={styles.text}>Completing authentication</p>
        </div>
    )
}

const styles = {
    container: {
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column' as const,
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#000000',
        gap: '16px',
    },
    spinner: {
        width: '40px',
        height: '40px',
        border: '1px solid #333333',
        borderTop: '1px solid #ffffff',
        borderRadius: '50%',
    },
    text: {
        color: 'rgba(255, 255, 255, 0.6)',
        fontSize: '13px',
        letterSpacing: '1px',
    },
}

export default OAuthCallback