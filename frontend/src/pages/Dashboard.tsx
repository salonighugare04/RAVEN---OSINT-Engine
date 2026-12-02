import { useNavigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { Navbar } from '@components/common/Navbar'
import { motion } from 'framer-motion'

const Dashboard: React.FC = () => {
    const navigate = useNavigate()
    const [user, setUser] = useState<any>(null)

    useEffect(() => {
        const stored = localStorage.getItem('user')
        if (stored) {
            setUser(JSON.parse(stored))
        }
    }, [])

    return (
        <div>
            <Navbar />
            <div style={styles.container}>
                <motion.div
                    style={styles.welcome}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.6 }}
                >
                    <h1 style={styles.title}>
                        Welcome{user?.full_name ? `, ${user.full_name}` : ''}
                    </h1>
                    <p style={styles.subtitle}>
                        Let's find some intelligence
                    </p>
                </motion.div>

                <motion.div
                    style={styles.actionGrid}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.6, delay: 0.2 }}
                >
                    <motion.button
                        onClick={() => navigate('/search')}
                        style={styles.actionBtn}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        <p style={styles.actionLabel}>Start Searching</p>
                        <p style={styles.actionDesc}>Investigate any username</p>
                    </motion.button>

                    <motion.button
                        onClick={() => navigate('/profile')}
                        style={styles.actionBtn}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        <p style={styles.actionLabel}>Profile Settings</p>
                        <p style={styles.actionDesc}>Manage your account</p>
                    </motion.button>
                </motion.div>
            </div>
        </div>
    )
}

const styles = {
    container: {
        minHeight: 'calc(100vh - 70px)',
        display: 'flex',
        flexDirection: 'column' as const,
        alignItems: 'center',
        justifyContent: 'center',
        padding: '60px 20px',
        backgroundColor: '#000000',
    },

    welcome: {
        textAlign: 'center' as const,
        marginBottom: '60px',
    },

    title: {
        fontSize: '52px',
        fontFamily: "'Playfair Display', serif",
        fontWeight: 700,
        marginBottom: '12px',
    },

    subtitle: {
        fontSize: '14px',
        color: 'rgba(255, 255, 255, 0.6)',
    },

    actionGrid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
        gap: '24px',
        maxWidth: '600px',
    },

    actionBtn: {
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid #ffffff',
        padding: '32px 24px',
        borderRadius: '2px',
        cursor: 'pointer',
        transition: 'all 0.2s ease',
        textAlign: 'center' as const,
    },

    actionLabel: {
        fontSize: '16px',
        fontWeight: 600,
        marginBottom: '8px',
        fontFamily: "'Playfair Display', serif",
    },

    actionDesc: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.6)',
        margin: 0,
    },
}

export default Dashboard