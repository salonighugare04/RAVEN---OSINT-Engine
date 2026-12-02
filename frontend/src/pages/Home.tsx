import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Spotlight } from '@components/ui/spotlight-new'

const Home: React.FC = () => {
    const navigate = useNavigate()

    const containerVariants = {
        hidden: { opacity: 0 },
        visible: {
            opacity: 1,
            transition: {
                staggerChildren: 0.1,
                delayChildren: 0.2,
            },
        },
    }

    const itemVariants = {
        hidden: { opacity: 0, y: 20 },
        visible: {
            opacity: 1,
            y: 0,
            transition: { duration: 0.6, ease: 'easeOut' },
        },
    }

    return (
        <div style={styles.page}>
            {/* Spotlight Background */}
            <div style={styles.spotlightContainer}>
                <Spotlight />
            </div>

            {/* Content */}
            <div style={styles.contentWrapper}>
                {/* Hero Section */}
                <motion.section
                    style={styles.hero}
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ duration: 0.8 }}
                >
                    <div style={styles.heroContent}>
                        <motion.div
                            initial={{ scale: 0.8, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            transition={{ duration: 0.7 }}
                        >
                            <h1 style={styles.logoText}>RAVEN</h1>
                        </motion.div>

                        <motion.h2
                            style={styles.heroTitle}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.6, delay: 0.2 }}
                        >
                            Open Source Intelligence Engine
                        </motion.h2>

                        <motion.p
                            style={styles.heroDesc}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.6, delay: 0.3 }}
                        >
                            Professional OSINT reconnaissance platform. Search, analyze, and discover
                            intelligence across the open web. Investigate any username across 300+ platforms.
                        </motion.p>

                        {/* Highlight Stats */}
                        <motion.div
                            style={styles.statsHighlight}
                            variants={containerVariants}
                            initial="hidden"
                            animate="visible"
                        >
                            <motion.div style={styles.stat} variants={itemVariants}>
                                <div style={styles.statNumber}>300+</div>
                                <div style={styles.statText}>Platforms</div>
                            </motion.div>
                            <motion.div style={styles.stat} variants={itemVariants}>
                                <div style={styles.statNumber}>Real-time</div>
                                <div style={styles.statText}>Results</div>
                            </motion.div>
                            <motion.div style={styles.stat} variants={itemVariants}>
                                <div style={styles.statNumber}>Instant</div>
                                <div style={styles.statText}>Intelligence</div>
                            </motion.div>
                        </motion.div>

                        <motion.div
                            style={styles.ctaGroup}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.6, delay: 0.5 }}
                        >
                            <motion.button
                                onClick={() => navigate('/search')}
                                style={styles.ctaPrimary}
                                whileHover={{ scale: 1.05 }}
                                whileTap={{ scale: 0.95 }}
                            >
                                Get Started
                            </motion.button>
                            <motion.button
                                onClick={() => navigate('/dashboard')}
                                style={styles.ctaSecondary}
                                whileHover={{ scale: 1.05 }}
                                whileTap={{ scale: 0.95 }}
                            >
                                Dashboard
                            </motion.button>
                        </motion.div>
                    </div>
                </motion.section>

                {/* Features */}
                <motion.section
                    style={styles.features}
                    variants={containerVariants}
                    initial="hidden"
                    whileInView="visible"
                    viewport={{ once: true }}
                >
                    <motion.h2 style={styles.sectionTitle} variants={itemVariants}>
                        Why Choose RAVEN?
                    </motion.h2>

                    <div style={styles.featureGrid}>
                        {[
                            {
                                title: 'Lightning Fast',
                                description:
                                    'Advanced reconnaissance across 300+ platforms in seconds. Real-time results at your fingertips.',
                            },
                            {
                                title: 'Precision Matching',
                                description:
                                    'AI-powered algorithms identify profiles with confidence scores and detailed analysis.',
                            },
                            {
                                title: 'Rich Intelligence',
                                description:
                                    'Comprehensive network graphs and visualizations reveal digital footprints instantly.',
                            },
                            {
                                title: 'Privacy First',
                                description:
                                    'Open source and transparent. Your data stays yours. No third-party tracking.',
                            },
                            {
                                title: 'Professional Reports',
                                description:
                                    'Export beautiful, data-driven reports in PDF, JSON, or text formats.',
                            },
                            {
                                title: 'Always Evolving',
                                description:
                                    'Built on the community. Transparent, auditable, and constantly improving.',
                            },
                        ].map((feature, idx) => (
                            <motion.div
                                key={idx}
                                style={styles.featureCard}
                                variants={itemVariants}
                                whileHover={{ y: -8 }}
                            >
                                <h3 style={styles.featureTitle}>{feature.title}</h3>
                                <p style={styles.featureDesc}>{feature.description}</p>
                            </motion.div>
                        ))}
                    </div>
                </motion.section>

                {/* How It Works */}
                <motion.section
                    style={styles.howItWorks}
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.8 }}
                >
                    <h2 style={styles.sectionTitle}>How It Works</h2>
                    <div style={styles.stepsGrid}>
                        {[
                            {
                                step: '1',
                                title: 'Enter Username',
                                description: 'Start with any username, email, or identifier',
                            },
                            {
                                step: '2',
                                title: 'Scan Platforms',
                                description: 'RAVEN searches 300+ platforms simultaneously',
                            },
                            {
                                step: '3',
                                title: 'Analyze Results',
                                description: 'Get beautiful network graphs and intelligence reports',
                            },
                        ].map((item, idx) => (
                            <motion.div
                                key={idx}
                                style={styles.stepCard}
                                initial={{ opacity: 0, x: -20 }}
                                whileInView={{ opacity: 1, x: 0 }}
                                viewport={{ once: true }}
                                transition={{ duration: 0.6, delay: idx * 0.1 }}
                            >
                                <div style={styles.stepNumber}>{item.step}</div>
                                <h3 style={styles.stepTitle}>{item.title}</h3>
                                <p style={styles.stepDesc}>{item.description}</p>
                            </motion.div>
                        ))}
                    </div>
                </motion.section>

                {/* Footer CTA */}
                <motion.section
                    style={styles.footerCta}
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.6 }}
                >
                    <h2 style={styles.footerCtaTitle}>
                        Ready to Uncover Hidden Intelligence?
                    </h2>
                    <p style={styles.footerCtaDesc}>
                        Join thousands of investigators, researchers, and security professionals using RAVEN
                    </p>

                    <motion.div
                        style={styles.ctaGroupFooter}
                        initial={{ opacity: 0 }}
                        whileInView={{ opacity: 1 }}
                        viewport={{ once: true }}
                        transition={{ duration: 0.6, delay: 0.2 }}
                    >
                        <motion.button
                            onClick={() => navigate('/search')}
                            style={styles.ctaPrimary}
                            whileHover={{ scale: 1.05 }}
                            whileTap={{ scale: 0.95 }}
                        >
                            Start Investigation Now
                        </motion.button>
                    </motion.div>
                </motion.section>
            </div>
        </div>
    )
}

const styles = {
    page: {
        minHeight: '100vh',
        backgroundColor: '#000000',
        overflow: 'hidden',
        position: 'relative' as const,
    },

    spotlightContainer: {
        position: 'fixed' as const,
        top: 0,
        left: 0,
        width: '100%',
        height: '100%',
        zIndex: 0,
        pointerEvents: 'none' as const,
    },

    contentWrapper: {
        position: 'relative' as const,
        zIndex: 10,
    },

    hero: {
        position: 'relative' as const,
        maxWidth: '1000px',
        margin: '0 auto',
        padding: '120px 24px 80px',
        textAlign: 'center' as const,
        minHeight: '80vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
    },

    heroContent: {
        display: 'flex',
        flexDirection: 'column' as const,
        alignItems: 'center',
        gap: '20px',
        position: 'relative' as const,
    },

    logoText: {
        fontSize: '72px',
        fontWeight: 800,
        background: 'linear-gradient(135deg, #ffffff 0%, #f5f5f5 100%)',
        WebkitBackgroundClip: 'text',
        WebkitTextFillColor: 'transparent',
        backgroundClip: 'text',
        margin: 0,
        letterSpacing: '4px',
        fontFamily: "'Playfair Display', serif",
    },

    heroTitle: {
        fontSize: '36px',
        fontWeight: 700,
        color: '#ffffff',
        margin: '0 0 12px 0',
        lineHeight: '1.3',
    },

    heroDesc: {
        fontSize: '16px',
        color: 'rgba(255, 255, 255, 0.7)',
        maxWidth: '700px',
        lineHeight: '1.8',
        margin: '0 0 24px 0',
    },

    statsHighlight: {
        display: 'grid',
        gridTemplateColumns: 'repeat(3, 1fr)',
        gap: '24px',
        width: '100%',
        maxWidth: '600px',
        margin: '32px 0',
    },

    stat: {
        backgroundColor: 'rgba(255, 255, 255, 0.05)',
        border: '1px solid rgba(255, 255, 255, 0.15)',
        padding: '20px 12px',
        borderRadius: '8px',
        backdropFilter: 'blur(8px)',
    },

    statNumber: {
        fontSize: '20px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '4px',
    },

    statText: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.6)',
        textTransform: 'uppercase' as const,
        letterSpacing: '0.5px',
    },

    ctaGroup: {
        display: 'flex',
        gap: '16px',
        marginTop: '32px',
        flexWrap: 'wrap' as const,
        justifyContent: 'center',
    },

    ctaPrimary: {
        backgroundColor: '#ffffff',
        color: '#000000',
        border: 'none',
        padding: '16px 40px',
        borderRadius: '8px',
        fontWeight: 700,
        fontSize: '15px',
        cursor: 'pointer',
        transition: 'all 0.3s ease',
        boxShadow: '0 8px 24px rgba(255, 255, 255, 0.2)',
    },

    ctaSecondary: {
        backgroundColor: 'transparent',
        color: '#ffffff',
        border: '2px solid #ffffff',
        padding: '14px 36px',
        borderRadius: '8px',
        fontWeight: 600,
        fontSize: '15px',
        cursor: 'pointer',
        transition: 'all 0.3s ease',
    },

    features: {
        maxWidth: '1200px',
        margin: '0 auto',
        padding: '100px 24px',
    },

    sectionTitle: {
        fontSize: '36px',
        fontWeight: 700,
        color: '#ffffff',
        textAlign: 'center' as const,
        marginBottom: '48px',
        fontFamily: "'Playfair Display', serif",
    },

    featureGrid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
        gap: '24px',
    },

    featureCard: {
        backgroundColor: 'rgba(10, 10, 10, 0.8)',
        border: '1px solid rgba(255, 255, 255, 0.15)',
        padding: '32px 24px',
        borderRadius: '12px',
        backdropFilter: 'blur(8px)',
        transition: 'all 0.3s ease',
    },

    featureTitle: {
        fontSize: '18px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '8px',
    },

    featureDesc: {
        fontSize: '13px',
        color: 'rgba(255, 255, 255, 0.6)',
        lineHeight: '1.7',
        margin: 0,
    },

    howItWorks: {
        maxWidth: '1200px',
        margin: '0 auto',
        padding: '100px 24px',
        borderTop: '1px solid rgba(255, 255, 255, 0.1)',
    },

    stepsGrid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
        gap: '32px',
    },

    stepCard: {
        display: 'flex',
        flexDirection: 'column' as const,
        alignItems: 'center',
        textAlign: 'center' as const,
    },

    stepNumber: {
        width: '60px',
        height: '60px',
        borderRadius: '50%',
        backgroundColor: 'rgba(255, 255, 255, 0.15)',
        border: '2px solid #ffffff',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        fontSize: '24px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '16px',
    },

    stepTitle: {
        fontSize: '18px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '8px',
    },

    stepDesc: {
        fontSize: '13px',
        color: 'rgba(255, 255, 255, 0.6)',
        lineHeight: '1.6',
    },

    footerCta: {
        maxWidth: '900px',
        margin: '0 auto',
        padding: '80px 24px',
        textAlign: 'center' as const,
        borderTop: '1px solid rgba(255, 255, 255, 0.1)',
    },

    footerCtaTitle: {
        fontSize: '32px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '12px',
        fontFamily: "'Playfair Display', serif",
    },

    footerCtaDesc: {
        fontSize: '15px',
        color: 'rgba(255, 255, 255, 0.6)',
        marginBottom: '32px',
        lineHeight: '1.6',
    },

    ctaGroupFooter: {
        display: 'flex',
        gap: '16px',
        justifyContent: 'center',
        flexWrap: 'wrap' as const,
    },
}

export default Home