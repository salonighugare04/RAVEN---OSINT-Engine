import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { authService } from '@services/authService'
import { motion } from 'framer-motion'

const Signup: React.FC = () => {
    const navigate = useNavigate()
    const [formData, setFormData] = useState({
        username: '',
        email: '',
        password: '',
        fullName: '',
    })
    const [errors, setErrors] = useState<Record<string, string>>({})
    const [loading, setLoading] = useState(false)
    const [step, setStep] = useState<'form' | 'otp'>('form')

    const validateForm = (): boolean => {
        const newErrors: Record<string, string> = {}

        if (!formData.username.trim()) {
            newErrors.username = 'Username required'
        } else if (formData.username.length < 3) {
            newErrors.username = 'Min 3 characters'
        }

        if (!formData.email.trim()) {
            newErrors.email = 'Email required'
        } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
            newErrors.email = 'Invalid email'
        }

        if (!formData.password.trim()) {
            newErrors.password = 'Password required'
        } else if (formData.password.length < 6) {
            newErrors.password = 'Min 6 characters'
        }

        setErrors(newErrors)
        return Object.keys(newErrors).length === 0
    }

    const handleSignup = async (e: React.FormEvent) => {
        e.preventDefault()

        if (!validateForm()) return

        setLoading(true)

        try {
            const result = await authService.signup(
                formData.username,
                formData.email,
                formData.password,
                formData.fullName
            )

            if (result.otp_sent) {
                setStep('otp')
            }
        } catch (err: any) {
            setErrors({
                form: err.response?.data?.detail || 'Signup failed',
            })
        } finally {
            setLoading(false)
        }
    }

    if (step === 'otp') {
        return <OTPVerification email={formData.email} onSuccess={() => navigate('/login')} />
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
                <p style={styles.subtitle}>Create Account</p>

                <form onSubmit={handleSignup} style={styles.form}>
                    <motion.div
                        style={styles.field}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.5, delay: 0.1 }}
                    >
                        <label style={styles.label}>Full Name</label>
                        <input
                            type="text"
                            value={formData.fullName}
                            onChange={(e) =>
                                setFormData({ ...formData, fullName: e.target.value })
                            }
                            placeholder="Your name"
                            style={styles.input}
                            disabled={loading}
                        />
                    </motion.div>

                    <motion.div
                        style={styles.field}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.5, delay: 0.15 }}
                    >
                        <label style={styles.label}>Username</label>
                        <input
                            type="text"
                            value={formData.username}
                            onChange={(e) =>
                                setFormData({ ...formData, username: e.target.value })
                            }
                            placeholder="Choose username"
                            style={styles.input}
                            disabled={loading}
                            required
                        />
                        {errors.username && (
                            <motion.p
                                style={styles.fieldError}
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                            >
                                {errors.username}
                            </motion.p>
                        )}
                    </motion.div>

                    <motion.div
                        style={styles.field}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.5, delay: 0.2 }}
                    >
                        <label style={styles.label}>Email</label>
                        <input
                            type="email"
                            value={formData.email}
                            onChange={(e) =>
                                setFormData({ ...formData, email: e.target.value })
                            }
                            placeholder="your@email.com"
                            style={styles.input}
                            disabled={loading}
                            required
                        />
                        {errors.email && (
                            <motion.p
                                style={styles.fieldError}
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                            >
                                {errors.email}
                            </motion.p>
                        )}
                    </motion.div>

                    <motion.div
                        style={styles.field}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.5, delay: 0.25 }}
                    >
                        <label style={styles.label}>Password</label>
                        <input
                            type="password"
                            value={formData.password}
                            onChange={(e) =>
                                setFormData({ ...formData, password: e.target.value })
                            }
                            placeholder="6+ characters"
                            style={styles.input}
                            disabled={loading}
                            required
                        />
                        {errors.password && (
                            <motion.p
                                style={styles.fieldError}
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                            >
                                {errors.password}
                            </motion.p>
                        )}
                    </motion.div>

                    {errors.form && (
                        <motion.div
                            style={styles.errorBox}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                        >
                            <p style={styles.errorText}>{errors.form}</p>
                        </motion.div>
                    )}

                    <motion.button
                        type="submit"
                        disabled={loading}
                        style={{
                            ...styles.submitBtn,
                            opacity: loading ? 0.6 : 1,
                            cursor: loading ? 'not-allowed' : 'pointer',
                        }}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        {loading ? 'Creating...' : 'Sign Up'}
                    </motion.button>
                </form>

                <p style={styles.footer}>
                    Have an account?{' '}
                    <Link to="/login" style={styles.link}>
                        Login
                    </Link>
                </p>
            </motion.div>
        </div>
    )
}

const OTPVerification: React.FC<{
    email: string
    onSuccess: () => void
}> = ({ email, onSuccess }) => {
    const [otp, setOtp] = useState('')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')
    const [resendCooldown, setResendCooldown] = useState(0)

    const handleVerify = async (e: React.FormEvent) => {
        e.preventDefault()
        setError('')
        setLoading(true)

        try {
            await authService.verifyOTP(email, otp)
            onSuccess()
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Verification failed')
        } finally {
            setLoading(false)
        }
    }

    const handleResend = async () => {
        try {
            await authService.resendOTP(email)
            setResendCooldown(60)
            const interval = setInterval(() => {
                setResendCooldown((prev) => {
                    if (prev <= 1) {
                        clearInterval(interval)
                        return 0
                    }
                    return prev - 1
                })
            }, 1000)
        } catch (err) {
            console.error('Resend failed:', err)
        }
    }

    return (
        <div style={styles.container}>
            <motion.div
                style={styles.card}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6 }}
            >
                <h1 style={styles.title}>Verify Email</h1>
                <p style={styles.subtitle}>Code sent to {email}</p>

                <form onSubmit={handleVerify} style={styles.form}>
                    <motion.div
                        style={styles.field}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.5, delay: 0.1 }}
                    >
                        <label style={styles.label}>6-Digit Code</label>
                        <input
                            type="text"
                            value={otp}
                            onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
                            placeholder="000000"
                            style={styles.otpInput}
                            disabled={loading}
                            required
                            maxLength={6}
                        />
                    </motion.div>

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
                        disabled={loading || otp.length !== 6}
                        style={{
                            ...styles.submitBtn,
                            opacity: (loading || otp.length !== 6) ? 0.5 : 1,
                            cursor: (loading || otp.length !== 6) ? 'not-allowed' : 'pointer',
                        }}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        {loading ? 'Verifying...' : 'Verify'}
                    </motion.button>
                </form>

                <motion.button
                    onClick={handleResend}
                    disabled={resendCooldown > 0}
                    style={{
                        ...styles.resendBtn,
                        opacity: resendCooldown > 0 ? 0.5 : 1,
                        cursor: resendCooldown > 0 ? 'not-allowed' : 'pointer',
                    }}
                    whileHover={{ opacity: 0.8 }}
                    whileTap={{ scale: 0.98 }}
                >
                    {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend Code'}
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
        padding: '20px',
        backgroundColor: '#000000',
    },
    card: {
        width: '100%',
        maxWidth: '360px',
        backgroundColor: '#000000',
        padding: 'clamp(32px, 5vw, 48px)',
    },
    title: {
        fontSize: 'clamp(32px, 6vw, 40px)',
        fontWeight: 700,
        marginBottom: '4px',
        color: '#ffffff',
        textAlign: 'center' as const,
        margin: '0 0 4px 0',
        fontFamily: "'Playfair Display', serif",
        letterSpacing: '1px',
    },
    subtitle: {
        fontSize: 'clamp(12px, 2.5vw, 13px)',
        color: 'rgba(255, 255, 255, 0.5)',
        textAlign: 'center' as const,
        marginBottom: '32px',
        margin: '0 0 32px 0',
        letterSpacing: '0.5px',
    },
    form: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '16px',
    },
    field: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '6px',
    },
    label: {
        fontSize: 'clamp(10px, 2vw, 11px)',
        color: 'rgba(255, 255, 255, 0.7)',
        fontWeight: 600,
        textTransform: 'uppercase' as const,
        letterSpacing: '0.5px',
    },
    input: {
        backgroundColor: '#0a0a0a',
        color: '#ffffff',
        border: '1px solid #333333',
        borderRadius: '2px',
        padding: '10px 12px',
        fontSize: 'clamp(12px, 2.5vw, 13px)',
        transition: 'border-color 0.2s ease',
        boxSizing: 'border-box' as const,
    },
    otpInput: {
        backgroundColor: '#0a0a0a',
        color: '#ffffff',
        border: '1px solid #ffffff',
        borderRadius: '2px',
        padding: '16px 12px',
        fontSize: '24px',
        letterSpacing: '12px',
        textAlign: 'center' as const,
        fontWeight: 600,
        fontFamily: 'monospace',
        boxSizing: 'border-box' as const,
    },
    errorBox: {
        backgroundColor: 'transparent',
        border: '1px solid #ef4444',
        borderRadius: '2px',
        padding: '10px 12px',
    },
    errorText: {
        color: '#ef4444',
        fontSize: 'clamp(11px, 2vw, 12px)',
        margin: '0',
    },
    fieldError: {
        color: '#ef4444',
        fontSize: 'clamp(10px, 2vw, 11px)',
        margin: '0',
    },
    submitBtn: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: '12px 16px',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        marginTop: '8px',
        fontSize: 'clamp(12px, 2.5vw, 13px)',
        transition: 'all 0.2s ease',
    },
    resendBtn: {
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid #ffffff',
        padding: '10px 16px',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: 'clamp(11px, 2vw, 12px)',
        marginTop: '16px',
        transition: 'all 0.2s ease',
    },
    footer: {
        textAlign: 'center' as const,
        fontSize: 'clamp(11px, 2vw, 12px)',
        color: 'rgba(255, 255, 255, 0.6)',
        marginTop: '24px',
    },
    link: {
        color: '#ffffff',
        textDecoration: 'none',
        fontWeight: 600,
    },
}

export default Signup