import { Link, useNavigate, useLocation } from 'react-router-dom'
import { useState } from 'react'

export const Navbar: React.FC = () => {
    const navigate = useNavigate()
    const location = useLocation()
    const [user, setUser] = useState(() => {
        const stored = localStorage.getItem('user')
        return stored ? JSON.parse(stored) : null
    })

    const handleLogout = () => {
        localStorage.removeItem('auth_token')
        localStorage.removeItem('user')
        navigate('/login')
    }

    const isActive = (path: string) => location.pathname === path

    if (!user) return null

    return (
        <nav style={styles.navbar}>
            <div style={styles.container}>
                <Link to="/dashboard" style={styles.logo}>
                    RAVEN
                </Link>

                <div style={styles.links}>
                    <Link
                        to="/dashboard"
                        style={{
                            ...styles.link,
                            opacity: isActive('/dashboard') ? 1 : 0.6,
                            borderBottom: isActive('/dashboard') ? '1px solid #ffffff' : 'none',
                        }}
                    >
                        Home
                    </Link>
                    <Link
                        to="/search"
                        style={{
                            ...styles.link,
                            opacity: isActive('/search') ? 1 : 0.6,
                            borderBottom: isActive('/search') ? '1px solid #ffffff' : 'none',
                        }}
                    >
                        Search
                    </Link>
                    <Link
                        to="/profile"
                        style={{
                            ...styles.link,
                            opacity: isActive('/profile') ? 1 : 0.6,
                            borderBottom: isActive('/profile') ? '1px solid #ffffff' : 'none',
                        }}
                    >
                        Profile
                    </Link>
                </div>

                <div style={styles.userMenu}>
                    <span style={styles.username}>{user.username}</span>
                    <button onClick={handleLogout} style={styles.logoutBtn}>
                        Logout
                    </button>
                </div>
            </div>
        </nav>
    )
}

const styles = {
    navbar: {
        backgroundColor: '#000000',
        borderBottom: '1px solid #1a1a1a',
        padding: '16px 0',
        position: 'sticky' as const,
        top: 0,
        zIndex: 50,
    },
    container: {
        maxWidth: '1400px',
        margin: '0 auto',
        padding: '0 40px',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    logo: {
        fontSize: '18px',
        fontWeight: 700,
        color: '#ffffff',
        textDecoration: 'none',
        letterSpacing: '2px',
        minWidth: '80px',
    },
    links: {
        display: 'flex',
        gap: '48px',
        flex: 1,
        justifyContent: 'center',
    },
    link: {
        color: '#ffffff',
        textDecoration: 'none',
        fontSize: '13px',
        fontWeight: 500,
        cursor: 'pointer',
        transition: 'all 0.2s ease',
        paddingBottom: '2px',
    },
    userMenu: {
        display: 'flex',
        gap: '20px',
        alignItems: 'center',
        minWidth: '200px',
        justifyContent: 'flex-end',
    },
    username: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.7)',
    },
    logoutBtn: {
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid #ffffff',
        padding: '6px 14px',
        borderRadius: '2px',
        cursor: 'pointer',
        fontSize: '12px',
        fontWeight: 500,
        transition: 'all 0.2s ease',
    },
}