import { useParams, useNavigate } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { searchService } from '@services/searchService'
import { Navbar } from '@components/common/Navbar'
import NetworkGraphVisualization from '@components/NetworkGraphVisualization'
import PlatformNetworkMap from '@components/PlatformNetworkMap'
import { motion } from 'framer-motion'

const Results: React.FC = () => {
    const { searchId } = useParams<{ searchId: string }>()
    const navigate = useNavigate()
    const [vizData, setVizData] = useState<any>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState('')
    const [downloading, setDownloading] = useState(false)

    useEffect(() => {
        const fetchResults = async () => {
            if (!searchId) return

            try {
                const data = await searchService.getVisualization(searchId)
                setVizData(data)
                setError('')
            } catch (err: any) {
                setError(err.message || 'Failed to load results')
            } finally {
                setLoading(false)
            }
        }

        fetchResults()
    }, [searchId])

    const handleDownloadPDF = async () => {
        if (!searchId) return

        setDownloading(true)
        try {
            const blob = await searchService.downloadPDF(searchId)
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `investigation-${searchId}.pdf`
            a.click()
            URL.revokeObjectURL(url)
        } catch (err: any) {
            if (err.response?.status === 501) {
                alert('PDF reports not available. Results are visible in the visualization.')
            } else {
                alert(`Download failed: ${err.response?.data?.detail || err.message}`)
            }
        } finally {
            setDownloading(false)
        }
    }

    if (loading) {
        return (
            <div>
                <Navbar />
                <div style={styles.loadingContainer}>
                    <motion.div
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: 'linear' }}
                        style={styles.spinner}
                    />
                </div>
            </div>
        )
    }

    if (error) {
        return (
            <div>
                <Navbar />
                <div style={styles.container}>
                    <div style={styles.errorBox}>
                        <p style={styles.errorText}>{error}</p>
                        <p style={styles.errorHint}>Try refreshing or start a new search</p>
                    </div>
                    <motion.button
                        onClick={() => navigate('/search')}
                        style={styles.backBtn}
                        whileHover={{ opacity: 0.8 }}
                        whileTap={{ scale: 0.98 }}
                    >
                        Back to Search
                    </motion.button>
                </div>
            </div>
        )
    }

    if (!vizData) {
        return (
            <div>
                <Navbar />
                <div style={styles.container}>
                    <p style={styles.noDataText}>No data available</p>
                </div>
            </div>
        )
    }

    const profiles = vizData.profiles || {}
    const confidence = Math.round((vizData.confidence?.overall || 0) * 100)
    const platformDist = vizData.platform_distribution || {}

    const strongMatches = profiles.strong_matches || []
    const possibleMatches = profiles.possible_matches || []
    const weakMatches = profiles.weak_matches || []
    const needsReview = profiles.needs_review || []

    const allProfiles = [
        ...strongMatches,
        ...possibleMatches,
        ...weakMatches,
        ...needsReview
    ]

    const totalProfiles = allProfiles.length
    const searchUsername = searchId?.split('_')[1] || 'User'

    return (
        <div>
            <Navbar />
            <div style={styles.container}>
                <motion.div
                    style={styles.card}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.6 }}
                >
                    {/* Header */}
                    <motion.div
                        style={styles.header}
                        initial={{ opacity: 0, y: -20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6 }}
                    >
                        <h1 style={styles.title}>Investigation Results</h1>
                        <div style={styles.statsGrid}>
                            <div style={styles.statBox}>
                                <span style={styles.statLabel}>Confidence</span>
                                <span style={styles.statValue}>{confidence}%</span>
                            </div>
                            <div style={styles.statBox}>
                                <span style={styles.statLabel}>Profiles Found</span>
                                <span style={styles.statValue}>{totalProfiles}</span>
                            </div>
                            <div style={styles.statBox}>
                                <span style={styles.statLabel}>Strong Matches</span>
                                <span style={styles.statValue}>{strongMatches.length}</span>
                            </div>
                            <div style={styles.statBox}>
                                <span style={styles.statLabel}>Platforms</span>
                                <span style={styles.statValue}>
                                    {Object.keys(platformDist.platforms || {}).length}
                                </span>
                            </div>
                        </div>
                    </motion.div>

                    {/* Summary */}
                    {vizData.summary && (
                        <motion.div
                            style={styles.section}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.6, delay: 0.1 }}
                        >
                            <h2 style={styles.sectionTitle}>Summary</h2>
                            <div style={styles.summaryBox}>
                                <p style={styles.summaryText}>{vizData.summary}</p>
                            </div>
                        </motion.div>
                    )}

                    {/* Network Graph - Proper spacing */}
                    {totalProfiles > 0 && (
                        <motion.div
                            style={styles.vizSection}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.6, delay: 0.2 }}
                        >
                            <h2 style={styles.sectionTitle}>Network Analysis</h2>
                            <div style={styles.vizContainer}>
                                <NetworkGraphVisualization
                                    profiles={allProfiles}
                                    searchUsername={searchUsername}
                                />
                            </div>
                        </motion.div>
                    )}

                    {/* Platform Map - Proper spacing */}
                    {totalProfiles > 0 && (
                        <motion.div
                            style={styles.vizSection}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.6, delay: 0.3 }}
                        >
                            <h2 style={styles.sectionTitle}>Platform Ecosystem</h2>
                            <div style={styles.vizContainer}>
                                <PlatformNetworkMap profiles={allProfiles} />
                            </div>
                        </motion.div>
                    )}

                    {/* Key Findings */}
                    {vizData.key_findings && vizData.key_findings.length > 0 && (
                        <motion.div
                            style={styles.section}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.6, delay: 0.4 }}
                        >
                            <h2 style={styles.sectionTitle}>Key Findings</h2>
                            <div style={styles.findingsList}>
                                {vizData.key_findings.map((finding: any, i: number) => (
                                    <motion.div
                                        key={i}
                                        style={styles.findingItem}
                                        initial={{ opacity: 0, x: -10 }}
                                        animate={{ opacity: 1, x: 0 }}
                                        transition={{ duration: 0.4, delay: i * 0.05 }}
                                    >
                                        <span style={styles.findingBullet}>&gt;</span>
                                        <span style={styles.findingText}>{finding}</span>
                                    </motion.div>
                                ))}
                            </div>
                        </motion.div>
                    )}

                    {/* Discovered Profiles */}
                    {totalProfiles > 0 ? (
                        <motion.div
                            style={styles.section}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            transition={{ duration: 0.6, delay: 0.5 }}
                        >
                            <h2 style={styles.sectionTitle}>Discovered Profiles ({totalProfiles})</h2>

                            {strongMatches.length > 0 && (
                                <div style={styles.profileSection}>
                                    <h3 style={styles.profileSectionTitle}>Strong Matches ({strongMatches.length})</h3>
                                    <div style={styles.profilesGrid}>
                                        {strongMatches.map((profile: any, i: number) => (
                                            <ProfileCard key={`strong-${i}`} profile={profile} type="strong" />
                                        ))}
                                    </div>
                                </div>
                            )}

                            {possibleMatches.length > 0 && (
                                <div style={styles.profileSection}>
                                    <h3 style={styles.profileSectionTitle}>Possible Matches ({possibleMatches.length})</h3>
                                    <div style={styles.profilesGrid}>
                                        {possibleMatches.map((profile: any, i: number) => (
                                            <ProfileCard key={`possible-${i}`} profile={profile} type="possible" />
                                        ))}
                                    </div>
                                </div>
                            )}

                            {weakMatches.length > 0 && (
                                <div style={styles.profileSection}>
                                    <h3 style={styles.profileSectionTitle}>Weak Matches ({weakMatches.length})</h3>
                                    <div style={styles.profilesGrid}>
                                        {weakMatches.map((profile: any, i: number) => (
                                            <ProfileCard key={`weak-${i}`} profile={profile} type="weak" />
                                        ))}
                                    </div>
                                </div>
                            )}

                            {needsReview.length > 0 && (
                                <div style={styles.profileSection}>
                                    <h3 style={styles.profileSectionTitle}>Needs Review ({needsReview.length})</h3>
                                    <div style={styles.profilesGrid}>
                                        {needsReview.map((profile: any, i: number) => (
                                            <ProfileCard key={`review-${i}`} profile={profile} type="review" />
                                        ))}
                                    </div>
                                </div>
                            )}
                        </motion.div>
                    ) : (
                        <div style={styles.section}>
                            <p style={styles.noProfilesText}>No matching profiles found</p>
                        </div>
                    )}

                    {/* Download Section */}
                    <motion.div
                        style={styles.section}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.6, delay: 0.6 }}
                    >
                        <h2 style={styles.sectionTitle}>Export</h2>
                        <motion.button
                            onClick={handleDownloadPDF}
                            disabled={downloading}
                            style={{
                                ...styles.downloadBtn,
                                opacity: downloading ? 0.5 : 1,
                                cursor: downloading ? 'not-allowed' : 'pointer'
                            }}
                            whileHover={{ opacity: 0.8 }}
                            whileTap={{ scale: 0.98 }}
                        >
                            {downloading ? 'Downloading...' : 'Download PDF'}
                        </motion.button>
                    </motion.div>

                    {/* Actions */}
                    <motion.div
                        style={styles.actions}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ duration: 0.6, delay: 0.7 }}
                    >
                        <motion.button
                            onClick={() => navigate('/search')}
                            style={styles.actionBtn}
                            whileHover={{ opacity: 0.8 }}
                            whileTap={{ scale: 0.98 }}
                        >
                            New Investigation
                        </motion.button>
                        <motion.button
                            onClick={() => navigate('/reports')}
                            style={styles.actionBtn}
                            whileHover={{ opacity: 0.8 }}
                            whileTap={{ scale: 0.98 }}
                        >
                            View Reports
                        </motion.button>
                    </motion.div>
                </motion.div>
            </div>
        </div>
    )
}

const ProfileCard: React.FC<{ profile: any; type: string }> = ({ profile, type }) => {
    const getConfidenceColor = () => {
        if (type === 'strong') return '#ffffff'
        if (type === 'possible') return 'rgba(255, 255, 255, 0.8)'
        if (type === 'weak') return 'rgba(255, 255, 255, 0.6)'
        return 'rgba(255, 255, 255, 0.4)'
    }

    return (
        <motion.a
            href={profile.url}
            target="_blank"
            rel="noopener noreferrer"
            style={{
                ...styles.profileCard,
                borderBottom: `2px solid ${getConfidenceColor()}`,
            }}
            whileHover={{ y: -2 }}
        >
            <div style={styles.profileCardHeader}>
                <span style={styles.platformBadge}>{profile.platform}</span>
                <span style={{ color: '#ffffff', fontSize: '12px', fontWeight: 600 }}>
                    {Math.round(profile.confidence * 100)}%
                </span>
            </div>
            <p style={styles.username}>{profile.username}</p>
            {profile.full_name && <p style={styles.fullName}>{profile.full_name}</p>}
            {profile.bio && <p style={styles.bio}>{profile.bio.substring(0, 60)}...</p>}
            <p style={styles.viewLink}>Visit</p>
        </motion.a>
    )
}

const styles = {
    loadingContainer: {
        minHeight: 'calc(100vh - 70px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#000000',
    },
    container: {
        minHeight: 'calc(100vh - 70px)',
        padding: '60px 20px 40px',
        maxWidth: '1100px',
        margin: '0 auto',
        backgroundColor: '#000000',
    },
    spinner: {
        width: '40px',
        height: '40px',
        border: '1px solid #333333',
        borderTop: '1px solid #ffffff',
        borderRadius: '50%',
    },
    card: {
        backgroundColor: '#000000',
        width: '100%',
    },
    header: {
        marginBottom: '60px',
    },
    title: {
        fontSize: 'clamp(28px, 6vw, 40px)',
        fontWeight: 700,
        color: '#ffffff',
        margin: '0 0 32px 0',
        fontFamily: "'Playfair Display', serif",
    },
    statsGrid: {
        display: 'grid' as const,
        gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
        gap: '20px',
    },
    statBox: {
        backgroundColor: 'transparent',
        padding: '16px 0',
        borderBottom: '1px solid #1a1a1a',
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '8px',
    },
    statLabel: {
        fontSize: 'clamp(10px, 2vw, 11px)',
        color: 'rgba(255, 255, 255, 0.5)',
        textTransform: 'uppercase' as const,
        fontWeight: 600,
        letterSpacing: '0.5px',
    },
    statValue: {
        fontSize: 'clamp(20px, 4vw, 24px)',
        fontWeight: 700,
        color: '#ffffff',
    },
    section: {
        marginBottom: '60px',
    },
    vizSection: {
        marginBottom: '80px',
    },
    vizContainer: {
        backgroundColor: 'transparent',
        padding: '40px 0',
        borderTop: '1px solid #1a1a1a',
        borderBottom: '1px solid #1a1a1a',
        width: '100%',
        overflow: 'hidden',
    },
    sectionTitle: {
        fontSize: 'clamp(16px, 3vw, 18px)',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '24px',
        textTransform: 'uppercase' as const,
        letterSpacing: '0.5px',
        fontFamily: "'Playfair Display', serif",
    },
    summaryBox: {
        backgroundColor: 'transparent',
        padding: '20px 0',
        borderBottom: '1px solid #1a1a1a',
    },
    summaryText: {
        fontSize: 'clamp(12px, 2vw, 13px)',
        color: 'rgba(255, 255, 255, 0.7)',
        lineHeight: '1.8',
        margin: '0',
    },
    findingsList: {
        display: 'flex',
        flexDirection: 'column' as const,
        gap: '12px',
    },
    findingItem: {
        display: 'flex',
        gap: '12px',
        backgroundColor: 'transparent',
        padding: '12px 0',
        borderBottom: '1px solid #1a1a1a',
    },
    findingBullet: {
        color: '#ffffff',
        fontWeight: 'bold',
        flexShrink: 0,
    },
    findingText: {
        fontSize: 'clamp(12px, 2vw, 13px)',
        color: 'rgba(255, 255, 255, 0.7)',
    },
    profileSection: {
        marginBottom: '40px',
    },
    profileSectionTitle: {
        fontSize: 'clamp(13px, 2.5vw, 14px)',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '16px',
        textTransform: 'uppercase' as const,
        letterSpacing: '0.3px',
    },
    profilesGrid: {
        display: 'grid' as const,
        gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
        gap: '16px',
    },
    profileCard: {
        backgroundColor: 'transparent',
        padding: '16px',
        borderBottom: '2px solid rgba(255, 255, 255, 0.3)',
        textDecoration: 'none',
        cursor: 'pointer',
        borderRadius: '2px',
        display: 'block',
        transition: 'all 0.2s ease',
    },
    profileCardHeader: {
        display: 'flex' as const,
        justifyContent: 'space-between' as const,
        alignItems: 'center' as const,
        marginBottom: '12px',
    },
    platformBadge: {
        fontSize: 'clamp(9px, 1.5vw, 10px)',
        fontWeight: 600,
        color: '#ffffff',
        textTransform: 'uppercase' as const,
        backgroundColor: 'transparent',
        border: '1px solid #333333',
        padding: '4px 8px',
        borderRadius: '2px',
    },
    username: {
        fontSize: 'clamp(12px, 2vw, 13px)',
        fontWeight: 600,
        color: '#ffffff',
        margin: '0 0 4px 0',
    },
    fullName: {
        fontSize: 'clamp(11px, 1.8vw, 12px)',
        color: 'rgba(255, 255, 255, 0.7)',
        margin: '0 0 4px 0',
    },
    bio: {
        fontSize: 'clamp(10px, 1.5vw, 11px)',
        color: 'rgba(255, 255, 255, 0.5)',
        margin: '0 0 8px 0',
        lineHeight: '1.4',
    },
    viewLink: {
        fontSize: 'clamp(10px, 1.5vw, 11px)',
        color: '#ffffff',
        margin: '0',
        fontWeight: 600,
    },
    noProfilesText: {
        textAlign: 'center' as const,
        color: 'rgba(255, 255, 255, 0.6)',
        fontSize: 'clamp(12px, 2vw, 13px)',
        padding: '32px',
    },
    downloadBtn: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: 'clamp(10px, 2vw, 12px) clamp(20px, 4vw, 24px)',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: 'clamp(12px, 2vw, 13px)',
        transition: 'all 0.2s ease',
    },
    actions: {
        display: 'flex' as const,
        gap: '16px',
        marginTop: '40px',
        paddingTop: '40px',
        borderTop: '1px solid #1a1a1a',
        flexWrap: 'wrap' as const,
    },
    actionBtn: {
        flex: 1,
        minWidth: '150px',
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '1px solid #ffffff',
        padding: 'clamp(10px, 2vw, 12px) clamp(20px, 4vw, 24px)',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: 'clamp(12px, 2vw, 13px)',
        transition: 'all 0.2s ease',
    },
    backBtn: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: '10px 24px',
        borderRadius: '2px',
        fontWeight: 600,
        cursor: 'pointer',
        fontSize: '13px',
        marginTop: '16px',
    },
    noDataText: {
        color: 'rgba(255, 255, 255, 0.6)',
        fontSize: '13px',
        textAlign: 'center' as const,
    },
    errorBox: {
        backgroundColor: 'transparent',
        border: '1px solid #ef4444',
        borderRadius: '2px',
        padding: '20px',
        marginBottom: '24px',
    },
    errorText: {
        color: '#ef4444',
        fontSize: '13px',
        margin: '0 0 8px 0',
        fontWeight: 600,
    },
    errorHint: {
        color: 'rgba(255, 255, 255, 0.5)',
        fontSize: '12px',
        margin: '0',
    },
}

export default Results