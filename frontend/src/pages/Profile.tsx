import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { authService } from '@services/authService'
import { Navbar } from '@components/common/Navbar'
import { motion } from 'framer-motion'

const Profile: React.FC = () => {
    const navigate = useNavigate()
    const [user, setUser] = useState<any>(null)
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const fetchUser = async () => {
            try {
                const userData = await authService.getCurrentUser()
                setUser(userData)
                localStorage.setItem('user', JSON.stringify(userData))
            } catch {
                const stored = localStorage.getItem('user')
                if (stored) {
                    setUser(JSON.parse(stored))
                }
            } finally {
                setLoading(false)
            }
        }
        fetchUser()
    }, [])

    const handleLogout = async () => {
        try {
            await authService.logout()
        } catch {
            localStorage.removeItem('auth_token')
            localStorage.removeItem('user')
        }
        navigate('/login')
    }

    if (loading) {
        return (
            <div>
                <Navbar />
                <div style={styles.container}>
                    <motion.div
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                        style={styles.spinner}
                    />
                </div>
            </div>
        )
    }

    return (
        <div>
            <Navbar />
            <div style={styles.container}>
                <motion.div
                    style={styles.card}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6 }}
                >
                    <h1 style={styles.title}>Profile</h1>

                    <div style={styles.fieldGroup}>
                        <div style={styles.field}>
                            <label style={styles.label}>Username</label>
                            <p style={styles.value}>{user?.username || '—'}</p>
                        </div>

                        <div style={styles.field}>
                            <label style={styles.label}>Email</label>
                            <p style={styles.value}>{user?.email || '—'}</p>
                        </div>

                        <div style={styles.field}>
                            <label style={styles.label}>Full Name</label>
                            <p style={styles.value}>{user?.full_name || '—'}</p>
                        </div>

                        <div style={styles.field}>
                            <label style={styles.label}>Member Since</label>
                            <p style={styles.value}>
                                {user?.created_at
                                    ? new Date(user.created_at).toLocaleDateString('en-US', {
                                        year: 'numeric',
                                        month: 'long',
                                        day: 'numeric',
                                    })
                                    : '—'}
                            </p>
                        </div>
                    </div>

                    <div style={styles.actions}>
                        <motion.button
                            onClick={handleLogout}
                            style={styles.logoutBtn}
                            whileHover={{ opacity: 0.8 }}
                            whileTap={{ scale: 0.98 }}
                        >
                            Logout
                        </motion.button>
                    </div>
                </motion.div>
            </div>
        </div>
    )
}

const styles = {
    container: {
        minHeight: 'calc(100vh - 70px)',
        padding: '60px 20px',
        maxWidth: '600px',
        margin: '0 auto',
        backgroundColor: '#000000',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
    },
    card: {
        backgroundColor: '#000000',
        padding: '48px',
        width: '100%',
    },
    title: {
        fontSize: '40px',
        fontWeight: 700,
        marginBottom: '40px',
        color: '#ffffff',
        fontFamily: "'Playfair Display', serif",
    },
    fieldGroup: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '32px',
        marginBottom: '40px',
    },
    field: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '8px',
    },
    label: {
        fontSize: '11px',
        color: 'rgba(255, 255, 255, 0.5)',
        fontWeight: 600,
        textTransform: 'uppercase' as const,
        letterSpacing: '0.5px',
    },
    value: {
        fontSize: '15px',
        color: '#ffffff',
        margin: 0,
        fontWeight: 500,
    },
    actions: {
        paddingTop: '32px',
        borderTop: '1px solid #1a1a1a',
    },
    logoutBtn: {
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid #ffffff',
        padding: '12px 32px',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: '13px',
        transition: 'all 0.2s ease',
    },
    spinner: {
        width: '40px',
        height: '40px',
        border: '1px solid #333333',
        borderTop: '1px solid #ffffff',
        borderRadius: '50%',
    },
}

export default Profile