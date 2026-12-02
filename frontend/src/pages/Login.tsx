import { useState, useEffect } from 'react'
import { useNavigate, Link, useSearchParams } from 'react-router-dom'
import { authService } from '@services/authService'
import { motion } from 'framer-motion'

const Login: React.FC = () => {
    const navigate = useNavigate()
    const [searchParams] = useSearchParams()
    const [username, setUsername] = useState('')
    const [password, setPassword] = useState('')
    const [error, setError] = useState(searchParams.get('error') || '')
    const [loading, setLoading] = useState(false)

    useEffect(() => {
        if (localStorage.getItem('auth_token')) {
            navigate('/dashboard')
        }
    }, [navigate])

    const handleLogin = async (e: React.FormEvent) => {
        e.preventDefault()
        setError('')
        setLoading(true)

        try {
            const result = await authService.login(username, password)
            if (result.access_token) {
                navigate('/dashboard')
            }
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Login failed')
        } finally {
            setLoading(false)
        }
    }

    const handleGitHubLogin = () => {
        authService.initiateGitHubLogin('/dashboard')
    }

    const handleGoogleLogin = () => {
        authService.initiateGoogleLogin('/dashboard')
    }

    return (
        <div style={styles.container}>
            <motion.div
                style={styles.card}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6 }}
            >
                <h1 style={styles.title}>RAVEN</h1>
                <p style={styles.subtitle}>Intelligence Platform</p>

                <form onSubmit={handleLogin} style={styles.form}>
                    <div style={styles.field}>
                        <label style={styles.label}>Username</label>
                        <input
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            placeholder="Enter username"
                            style={styles.input}
                            required
                            disabled={loading}
                        />
                    </div>

                    <div style={styles.field}>
                        <label style={styles.label}>Password</label>
                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            placeholder="Enter password"
                            style={styles.input}
                            required
                            disabled={loading}
                        />
                    </div>

                    {error && (
                        <motion.div
                            style={styles.errorBox}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                        >
                            <p style={styles.errorText}>{error}</p>
                        </motion.div>
                    )}

                    <motion.button
                        type="submit"
                        disabled={loading}
                        style={styles.submitBtn}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        {loading ? 'Logging in...' : 'Login'}
                    </motion.button>
                </form>

                <div style={styles.oauthButtons}>
                    <motion.button
                        onClick={handleGitHubLogin}
                        disabled={loading}
                        style={styles.oauthBtn}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        GitHub
                    </motion.button>
                    <motion.button
                        onClick={handleGoogleLogin}
                        disabled={loading}
                        style={styles.oauthBtn}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Google
                    </motion.button>
                </div>

                <p style={styles.footer}>
                    No account?{' '}
                    <Link to="/signup" style={styles.link}>
                        Sign up
                    </Link>
                </p>
            </motion.div>
        </div>
    )
}

const styles = {
    container: {
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '20px',
        backgroundColor: '#000000',
    },
    card: {
        width: '100%',
        maxWidth: '360px',
        backgroundColor: '#000000',
        padding: '48px 32px',
    },
    title: {
        fontSize: '40px',
        fontWeight: 700,
        marginBottom: '4px',
        color: '#ffffff',
        textAlign: 'center' as const,
        fontFamily: "'Playfair Display', serif",
        letterSpacing: '1px',
    },
    subtitle: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.5)',
        textAlign: 'center' as const,
        marginBottom: '32px',
        letterSpacing: '1px',
    },
    form: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '16px',
        marginBottom: '24px',
    },
    field: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '6px',
    },
    label: {
        fontSize: '11px',
        color: 'rgba(255, 255, 255, 0.7)',
        fontWeight: 500,
        textTransform: 'uppercase' as const,
        letterSpacing: '0.5px',
    },
    input: {
        backgroundColor: '#0a0a0a',
        color: '#ffffff',
        border: '1px solid #333333',
        borderRadius: '2px',
        padding: '10px 12px',
        fontSize: '13px',
        transition: 'border-color 0.2s ease',
    },
    submitBtn: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: '12px 16px',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: '13px',
        transition: 'all 0.2s ease',
    },
    errorBox: {
        backgroundColor: 'transparent',
        border: '1px solid #ef4444',
        borderRadius: '2px',
        padding: '10px 12px',
    },
    errorText: {
        color: '#ef4444',
        fontSize: '12px',
        margin: '0',
    },
    oauthButtons: {
        display: 'flex',
        gap: '12px',
        marginBottom: '24px',
    },
    oauthBtn: {
        flex: 1,
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid #ffffff',
        padding: '10px 12px',
        borderRadius: '2px',
        cursor: 'pointer',
        fontSize: '12px',
        fontWeight: 500,
        transition: 'all 0.2s ease',
    },
    footer: {
        textAlign: 'center' as const,
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.6)',
    },
    link: {
        color: '#ffffff',
        textDecoration: 'none',
        cursor: 'pointer',
        fontWeight: 500,
    },
}

export default Login