import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { searchService } from '@services/searchService'
import { Navbar } from '@components/common/Navbar'
import { motion } from 'framer-motion'

const Search: React.FC = () => {
    const navigate = useNavigate()
    const [fullName, setFullName] = useState('')
    const [usernames, setUsernames] = useState([''])
    const [emails, setEmails] = useState([''])
    const [phones, setPhones] = useState([''])
    const [mode, setMode] = useState<'fast' | 'balanced' | 'deep'>('balanced')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')

    const addUsername = () => {
        if (usernames.length < 10) {
            setUsernames([...usernames, ''])
        }
    }

    const removeUsername = (index: number) => {
        setUsernames(usernames.filter((_, i) => i !== index))
    }

    const updateUsername = (index: number, value: string) => {
        const updated = [...usernames]
        updated[index] = value
        setUsernames(updated)
    }

    const addEmail = () => {
        if (emails.length < 10) {
            setEmails([...emails, ''])
        }
    }

    const removeEmail = (index: number) => {
        setEmails(emails.filter((_, i) => i !== index))
    }

    const updateEmail = (index: number, value: string) => {
        const updated = [...emails]
        updated[index] = value
        setEmails(updated)
    }

    const addPhone = () => {
        if (phones.length < 10) {
            setPhones([...phones, ''])
        }
    }

    const removePhone = (index: number) => {
        setPhones(phones.filter((_, i) => i !== index))
    }

    const updatePhone = (index: number, value: string) => {
        const updated = [...phones]
        updated[index] = value
        setPhones(updated)
    }

    const handleSearch = async (e: React.FormEvent) => {
        e.preventDefault()

        const filledUsernames = usernames.filter(u => u.trim())
        const filledEmails = emails.filter(e => e.trim())
        const filledPhones = phones.filter(p => p.trim())

        const hasInput = fullName || filledUsernames.length > 0 || filledEmails.length > 0 || filledPhones.length > 0

        if (!hasInput) {
            setError('Enter at least one search parameter')
            return
        }

        setError('')
        setLoading(true)

        try {
            const result = await searchService.createSearch({
                full_name: fullName || undefined,
                username: filledUsernames.length > 0 ? filledUsernames.join(',') : undefined,
                email: filledEmails.length > 0 ? filledEmails.join(',') : undefined,
                phone: filledPhones.length > 0 ? filledPhones.join(',') : undefined,
                search_mode: mode,
            })

            navigate(`/search/${result.search_id}`)
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Search failed')
        } finally {
            setLoading(false)
        }
    }

    return (
        <div style={styles.page}>
            <Navbar />
            <div style={styles.container}>
                <motion.div
                    style={styles.wrapper}
                    initial={{ opacity: 0, y: 30 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.7 }}
                >
                    {/* Header */}
                    <div style={styles.header}>
                        <h1 style={styles.title}>Start Investigation</h1>
                        <p style={styles.subtitle}>Search across 300+ platforms instantly</p>
                        <div style={styles.divider} />
                    </div>

                    {/* Form */}
                    <form onSubmit={handleSearch} style={styles.form}>
                        {/* Full Name */}
                        <motion.div
                            style={styles.fieldGroup}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.5, delay: 0.1 }}
                        >
                            <label style={styles.label}>Full Name</label>
                            <input
                                type="text"
                                value={fullName}
                                onChange={(e) => setFullName(e.target.value)}
                                placeholder="John Doe"
                                style={styles.input}
                                disabled={loading}
                            />
                        </motion.div>

                        {/* Usernames - Grid Layout */}
                        <motion.div
                            style={styles.fieldGroup}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.5, delay: 0.15 }}
                        >
                            <div style={styles.labelRow}>
                                <label style={styles.label}>Usernames</label>
                                {usernames.length < 10 && (
                                    <motion.button
                                        type="button"
                                        onClick={addUsername}
                                        style={styles.addBtnCompact}
                                        disabled={loading}
                                        whileHover={{ backgroundColor: 'rgba(255, 255, 255, 0.08)' }}
                                        whileTap={{ scale: 0.98 }}
                                    >
                                        + Add
                                    </motion.button>
                                )}
                            </div>
                            <div style={styles.inputGrid}>
                                {usernames.map((username, index) => (
                                    <motion.div
                                        key={index}
                                        style={styles.inputWrapper}
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        transition={{ duration: 0.3 }}
                                    >
                                        <span style={styles.inputLabel}>{index + 1}.</span>
                                        <input
                                            type="text"
                                            value={username}
                                            onChange={(e) => updateUsername(index, e.target.value)}
                                            placeholder="Username"
                                            style={styles.input}
                                            disabled={loading}
                                        />
                                        {usernames.length > 1 && (
                                            <motion.button
                                                type="button"
                                                onClick={() => removeUsername(index)}
                                                style={styles.removeBtn}
                                                disabled={loading}
                                                whileHover={{ backgroundColor: 'rgba(239, 68, 68, 0.15)' }}
                                                whileTap={{ scale: 0.95 }}
                                            >
                                                ✕
                                            </motion.button>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        </motion.div>

                        {/* Emails - Grid Layout */}
                        <motion.div
                            style={styles.fieldGroup}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.5, delay: 0.2 }}
                        >
                            <div style={styles.labelRow}>
                                <label style={styles.label}>Email Addresses</label>

                            </div>
                            <div style={styles.inputGrid}>
                                {emails.map((email, index) => (
                                    <motion.div
                                        key={index}
                                        style={styles.inputWrapper}
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        transition={{ duration: 0.3 }}
                                    >
                                        <span style={styles.inputLabel}>{index + 1}.</span>
                                        <input
                                            type="email"
                                            value={email}
                                            onChange={(e) => updateEmail(index, e.target.value)}
                                            placeholder="Email"
                                            style={styles.input}
                                            disabled={loading}
                                        />
                                        {emails.length > 1 && (
                                            <motion.button
                                                type="button"
                                                onClick={() => removeEmail(index)}
                                                style={styles.removeBtn}
                                                disabled={loading}
                                                whileHover={{ backgroundColor: 'rgba(239, 68, 68, 0.15)' }}
                                                whileTap={{ scale: 0.95 }}
                                            >
                                                ✕
                                            </motion.button>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        </motion.div>

                        {/* Phones - Grid Layout */}
                        <motion.div
                            style={styles.fieldGroup}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.5, delay: 0.25 }}
                        >
                            <div style={styles.labelRow}>
                                <label style={styles.label}>Phone Numbers</label>

                            </div>
                            <div style={styles.inputGrid}>
                                {phones.map((phone, index) => (
                                    <motion.div
                                        key={index}
                                        style={styles.inputWrapper}
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        transition={{ duration: 0.3 }}
                                    >
                                        <span style={styles.inputLabel}>{index + 1}.</span>
                                        <input
                                            type="tel"
                                            value={phone}
                                            onChange={(e) => updatePhone(index, e.target.value)}
                                            placeholder="Phone"
                                            style={styles.input}
                                            disabled={loading}
                                        />
                                        {phones.length > 1 && (
                                            <motion.button
                                                type="button"
                                                onClick={() => removePhone(index)}
                                                style={styles.removeBtn}
                                                disabled={loading}
                                                whileHover={{ backgroundColor: 'rgba(239, 68, 68, 0.15)' }}
                                                whileTap={{ scale: 0.95 }}
                                            >
                                                ✕
                                            </motion.button>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        </motion.div>

                        {/* Search Mode */}
                        <motion.div
                            style={styles.fieldGroup}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.5, delay: 0.3 }}
                        >
                            <label style={styles.label}>Search Mode</label>
                            <div style={styles.modeOptions}>
                                {(['fast', 'balanced', 'deep'] as const).map((m) => (
                                    <motion.label
                                        key={m}
                                        style={{
                                            ...styles.radioLabel,
                                            backgroundColor: mode === m ? 'rgba(255, 255, 255, 0.1)' : 'transparent',
                                            borderLeft: mode === m ? '2px solid #ffffff' : '2px solid transparent',
                                        }}
                                        whileHover={{ backgroundColor: 'rgba(255, 255, 255, 0.05)' }}
                                    >
                                        <input
                                            type="radio"
                                            value={m}
                                            checked={mode === m}
                                            onChange={(e) => setMode(e.target.value as any)}
                                            disabled={loading}
                                            style={{ cursor: 'pointer' }}
                                        />
                                        <span style={styles.modeLabel}>{m.charAt(0).toUpperCase() + m.slice(1)}</span>
                                        <span style={styles.modeDesc}>
                                            {m === 'fast' && '(Quick scan)'}
                                            {m === 'balanced' && '(Recommended)'}
                                            {m === 'deep' && '(Thorough)'}
                                        </span>
                                    </motion.label>
                                ))}
                            </div>
                        </motion.div>

                        {/* Error Message */}
                        {error && (
                            <motion.div
                                style={styles.errorBox}
                                initial={{ opacity: 0, y: -10 }}
                                animate={{ opacity: 1, y: 0 }}
                            >
                                <p style={styles.error}>{error}</p>
                            </motion.div>
                        )}

                        {/* Submit Button */}
                        <motion.button
                            type="submit"
                            disabled={loading}
                            style={{
                                ...styles.submitBtn,
                                opacity: loading ? 0.6 : 1,
                                cursor: loading ? 'not-allowed' : 'pointer',
                            }}
                            whileHover={{ opacity: 0.9, transform: 'translateY(-2px)' }}
                            whileTap={{ scale: 0.98 }}
                        >
                            {loading ? 'Starting Investigation...' : 'Start Investigation'}
                        </motion.button>
                    </form>
                </motion.div>
            </div>
        </div>
    )
}

const styles = {
    page: {
        minHeight: '100vh',
        backgroundColor: '#000000',
        paddingBottom: '40px',
    },
    container: {
        minHeight: 'calc(100vh - 70px)',
        padding: '60px 20px 40px',
        maxWidth: '700px',
        margin: '0 auto',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
    },
    wrapper: {
        width: '100%',
    },
    header: {
        textAlign: 'center' as const,
        marginBottom: '48px',
    },
    title: {
        fontSize: 'clamp(32px, 8vw, 48px)',
        fontWeight: 700,
        color: '#ffffff',
        margin: '0 0 12px 0',
        fontFamily: "'Playfair Display', serif",
        letterSpacing: '-0.5px',
    },
    subtitle: {
        fontSize: 'clamp(14px, 3vw, 16px)',
        color: 'rgba(255, 255, 255, 0.6)',
        margin: '0 0 24px 0',
        lineHeight: 1.5,
    },
    divider: {
        height: '1px',
        backgroundColor: 'rgba(255, 255, 255, 0.1)',
        margin: '0',
    },
    form: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '28px',
    },
    fieldGroup: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '12px',
    },
    labelRow: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
    },
    label: {
        fontSize: '11px',
        color: 'rgba(255, 255, 255, 0.5)',
        fontWeight: 700,
        textTransform: 'uppercase' as const,
        letterSpacing: '1px',
    },
    addBtnCompact: {
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid rgba(255, 255, 255, 0.2)',
        padding: '6px 10px',
        borderRadius: '3px',
        cursor: 'pointer',
        fontSize: '11px',
        fontWeight: 600,
        transition: 'all 0.2s ease',
    },
    inputGrid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
        gap: '12px',
    },
    inputWrapper: {
        display: 'flex',
        gap: '8px',
        alignItems: 'center',
    },
    inputLabel: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.4)',
        fontWeight: 600,
        minWidth: '20px',
        textAlign: 'center' as const,
    },
    input: {
        flex: 1,
        backgroundColor: '#0a0a0a',
        color: '#ffffff',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        borderRadius: '3px',
        padding: '12px 14px',
        fontSize: 'clamp(13px, 2.5vw, 14px)',
        transition: 'all 0.2s ease',
        boxSizing: 'border-box' as const,
        fontFamily: 'inherit',
        outline: 'none',
    },
    removeBtn: {
        backgroundColor: 'transparent',
        color: '#ef4444',
        border: '1px solid #ef4444',
        width: '36px',
        height: '36px',
        minWidth: '36px',
        borderRadius: '3px',
        cursor: 'pointer',
        fontSize: '14px',
        fontWeight: 600,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transition: 'all 0.2s ease',
        flexShrink: 0,
    },
    modeOptions: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
        gap: '12px',
    },
    radioLabel: {
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        cursor: 'pointer',
        padding: '12px 14px',
        borderRadius: '3px',
        transition: 'all 0.2s ease',
    },
    modeLabel: {
        fontSize: 'clamp(13px, 2.5vw, 14px)',
        color: '#ffffff',
        fontWeight: 600,
    },
    modeDesc: {
        fontSize: '11px',
        color: 'rgba(255, 255, 255, 0.4)',
        marginLeft: 'auto',
    },
    errorBox: {
        backgroundColor: 'rgba(239, 68, 68, 0.1)',
        border: '1px solid rgba(239, 68, 68, 0.3)',
        borderRadius: '3px',
        padding: '12px 14px',
        marginTop: '8px',
    },
    error: {
        color: '#ef4444',
        fontSize: 'clamp(12px, 2vw, 13px)',
        margin: '0',
        fontWeight: 500,
    },
    submitBtn: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: '14px 24px',
        borderRadius: '3px',
        fontWeight: 700,
        cursor: 'pointer',
        fontSize: 'clamp(13px, 2.5vw, 14px)',
        marginTop: '12px',
        transition: 'all 0.2s ease',
        letterSpacing: '0.5px',
    },
}

export default Search