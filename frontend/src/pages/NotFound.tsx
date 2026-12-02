import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'

const NotFound: React.FC = () => {
    const navigate = useNavigate()

    return (
        <div style={styles.container}>
            <motion.div
                style={styles.content}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6 }}
            >
                <h1 style={styles.code}>404</h1>
                <h2 style={styles.title}>Not Found</h2>
                <p style={styles.desc}>
                    The page you're looking for doesn't exist or has been moved.
                </p>
                <motion.button
                    onClick={() => navigate('/')}
                    style={styles.btn}
                    whileHover={{ opacity: 0.8 }}
                    whileTap={{ scale: 0.98 }}
                >
                    Go Home
                </motion.button>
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
        backgroundColor: '#000000',
    },
    content: {
        textAlign: 'center' as const,
        maxWidth: '400px',
        padding: '40px 20px',
    },
    code: {
        fontSize: '80px',
        fontWeight: 700,
        color: '#ffffff',
        margin: '0 0 12px 0',
        fontFamily: "'Playfair Display', serif",
    },
    title: {
        fontSize: '28px',
        fontWeight: 700,
        color: '#ffffff',
        margin: '0 0 16px 0',
        fontFamily: "'Playfair Display', serif",
    },
    desc: {
        fontSize: '13px',
        color: 'rgba(255, 255, 255, 0.6)',
        marginBottom: '32px',
        lineHeight: '1.6',
    },
    btn: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: '12px 32px',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: '13px',
        transition: 'all 0.2s ease',
    },
}

export default NotFound