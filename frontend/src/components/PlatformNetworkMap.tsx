import { useMemo } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts'

interface PlatformNetworkMapProps {
    profiles: any[]
}

const PlatformNetworkMap: React.FC<PlatformNetworkMapProps> = ({ profiles }) => {
    const platformData = useMemo(() => {
        const platformMap = new Map<string, {
            count: number
            avgConfidence: number
            platforms: string[]
        }>()

        profiles.forEach((profile) => {
            const platform = profile.platform
            if (!platformMap.has(platform)) {
                platformMap.set(platform, {
                    count: 0,
                    avgConfidence: 0,
                    platforms: [],
                })
            }

            const data = platformMap.get(platform)!
            data.count += 1
            data.avgConfidence += profile.confidence || 0
        })

        // Convert to array and sort
        return Array.from(platformMap.entries())
            .map(([platform, data]) => ({
                name: platform,
                profiles: data.count,
                confidence: Math.round((data.avgConfidence / data.count) * 100),
                avgConfidence: data.avgConfidence / data.count,
            }))
            .sort((a, b) => b.profiles - a.profiles)
    }, [profiles])

    const confidenceBreakdown = useMemo(() => {
        const breakdown = {
            'High (>90%)': 0,
            'Medium (60-90%)': 0,
            'Low (30-60%)': 0,
            'Weak (<30%)': 0,
        }

        profiles.forEach((profile) => {
            const conf = profile.confidence || 0
            if (conf > 0.9) breakdown['High (>90%)'] += 1
            else if (conf > 0.6) breakdown['Medium (60-90%)'] += 1
            else if (conf > 0.3) breakdown['Low (30-60%)'] += 1
            else breakdown['Weak (<30%)'] += 1
        })

        return Object.entries(breakdown).map(([name, value]) => ({
            name,
            value,
        }))
    }, [profiles])

    const COLORS = ['#22c55e', '#eab308', '#f97316', '#ef4444']

    return (
        <div style={styles.container}>
            <div style={styles.section}>
                <h2 style={styles.sectionTitle}>📊 Platform Distribution</h2>
                <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={platformData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#333333" />
                        <XAxis
                            dataKey="name"
                            stroke="rgba(255, 255, 255, 0.5)"
                            style={{ fontSize: '12px' }}
                            angle={-45}
                            textAnchor="end"
                            height={100}
                        />
                        <YAxis stroke="rgba(255, 255, 255, 0.5)" style={{ fontSize: '12px' }} />
                        <Tooltip
                            contentStyle={{
                                backgroundColor: '#0a0a0a',
                                border: '1px solid #e8dcc4',
                                borderRadius: '4px',
                            }}
                            labelStyle={{ color: '#e8dcc4' }}
                        />
                        <Bar dataKey="profiles" fill="#e8dcc4" radius={[4, 4, 0, 0]} />
                    </BarChart>
                </ResponsiveContainer>
            </div>

            <div style={styles.section}>
                <h2 style={styles.sectionTitle}>💯 Confidence Breakdown</h2>
                <ResponsiveContainer width="100%" height={300}>
                    <PieChart>
                        <Pie
                            data={confidenceBreakdown}
                            cx="50%"
                            cy="50%"
                            labelLine={false}
                            label={({ name, value }) => `${name}: ${value}`}
                            outerRadius={100}
                            fill="#8884d8"
                            dataKey="value"
                        >
                            {confidenceBreakdown.map((entry, index) => (
                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                            ))}
                        </Pie>
                        <Tooltip
                            contentStyle={{
                                backgroundColor: '#0a0a0a',
                                border: '1px solid #e8dcc4',
                            }}
                        />
                    </PieChart>
                </ResponsiveContainer>
            </div>

            <div style={styles.section}>
                <h2 style={styles.sectionTitle}>🔗 Platform Ecosystem</h2>
                <div style={styles.platformGrid}>
                    {platformData.map((platform, idx) => (
                        <div key={idx} style={styles.platformCard}>
                            <div style={styles.platformHeader}>
                                <span style={styles.platformName}>{platform.name}</span>
                                <span style={styles.platformCount}>{platform.profiles}</span>
                            </div>
                            <div style={styles.confidenceBar}>
                                <div
                                    style={{
                                        ...styles.confidenceFill,
                                        width: `${platform.confidence}%`,
                                        backgroundColor:
                                            platform.confidence > 90
                                                ? '#22c55e'
                                                : platform.confidence > 60
                                                    ? '#eab308'
                                                    : '#f97316',
                                    }}
                                />
                            </div>
                            <span style={styles.confidenceText}>{platform.confidence}% avg</span>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    )
}

const styles = {
    container: {
        backgroundColor: '#000000',
        padding: '24px',
        borderTop: '2px solid #e8dcc4',
        marginBottom: '40px',
    },
    section: {
        marginBottom: '40px',
    },
    sectionTitle: {
        fontSize: '18px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '20px',
        textTransform: 'uppercase' as const,
        letterSpacing: '0.5px',
    },
    platformGrid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
        gap: '12px',
    },
    platformCard: {
        backgroundColor: '#0a0a0a',
        padding: '16px',
        borderLeft: '3px solid #e8dcc4',
        borderRadius: '4px',
    },
    platformHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        marginBottom: '12px',
    },
    platformName: {
        fontSize: '13px',
        fontWeight: 600,
        color: '#e8dcc4',
    },
    platformCount: {
        fontSize: '14px',
        fontWeight: 700,
        color: '#e8dcc4',
    },
    confidenceBar: {
        width: '100%',
        height: '4px',
        backgroundColor: '#333333',
        borderRadius: '2px',
        overflow: 'hidden',
        marginBottom: '8px',
    },
    confidenceFill: {
        height: '100%',
        transition: 'width 0.3s ease',
    },
    confidenceText: {
        fontSize: '11px',
        color: 'rgba(255, 255, 255, 0.6)',
    },
}

export default PlatformNetworkMap