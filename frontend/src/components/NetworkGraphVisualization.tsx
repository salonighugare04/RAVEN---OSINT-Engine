import { useEffect, useRef, useState } from 'react'
import * as d3 from 'd3'

interface NetworkNode {
    id: string
    label: string
    type: 'user' | 'profile'
    platform?: string
    url?: string
    confidence?: number
    username?: string
    fx?: number | null
    fy?: number | null
}

interface NetworkEdge {
    source: string | NetworkNode
    target: string | NetworkNode
    weight: number
}

interface NetworkGraphProps {
    profiles: any[]
    searchUsername: string
}

const NetworkGraphVisualization: React.FC<NetworkGraphProps> = ({
    profiles,
    searchUsername,
}) => {
    const svgRef = useRef<SVGSVGElement | null>(null)
    const containerRef = useRef<HTMLDivElement | null>(null)
    const [selectedNode, setSelectedNode] = useState<NetworkNode | null>(null)
    const simulationRef = useRef<any>(null)
    const nodesRef = useRef<NetworkNode[]>([])

    useEffect(() => {
        if (!svgRef.current || !containerRef.current || profiles.length === 0) return

        // ==================== BUILD GRAPH DATA ====================
        const nodes: NetworkNode[] = [
            {
                id: 'search_user',
                label: `@${searchUsername}`,
                type: 'user',
                confidence: 1.0,
                fx: undefined,
                fy: undefined,
            },
        ]

        // ✅ FIX: Create unique edges ONLY from central to each platform
        // Group profiles by platform to avoid duplicates
        const platformMap = new Map<string, any>()

        profiles.forEach((profile) => {
            if (!platformMap.has(profile.platform)) {
                platformMap.set(profile.platform, profile)
            }
        })

        const edges: NetworkEdge[] = []

        // Add one node per PLATFORM (not per profile)
        platformMap.forEach((profile, platform) => {
            const nodeId = `platform_${platform}`

            nodes.push({
                id: nodeId,
                label: platform,
                type: 'profile',
                platform: platform,
                url: profile.url,
                confidence: profile.confidence || 0,
                username: profile.username,
                fx: undefined,
                fy: undefined,
            })

            // ✅ ONLY edge from center to this platform
            edges.push({
                source: 'search_user',
                target: nodeId,
                weight: profile.confidence || 0.5,
            })
        })

        nodesRef.current = nodes

        // ==================== SETUP SVG ====================
        const container = containerRef.current
        const width = container.clientWidth
        const height = Math.max(600, width * 0.75)
        const centerX = width / 2
        const centerY = height / 2

        d3.select(svgRef.current).selectAll('*').remove()

        const svg = d3.select(svgRef.current)
            .attr('width', width)
            .attr('height', height)
            .attr('viewBox', [0, 0, width, height])

        // ==================== CREATE FORCE SIMULATION ====================
        // ✅ Much looser forces for better dragging
        const simulation = d3.forceSimulation(nodes as any)
            .force('link', d3.forceLink(edges as any)
                .id((d: any) => d.id)
                .distance(() => 200) // ✅ Looser distance
                .strength(0.2) // ✅ Weak link force
            )
            .force('charge', d3.forceManyBody()
                .strength((d: any) => {
                    // ✅ Weaker repulsion
                    return d.type === 'user' ? -300 : -200
                })
                .distanceMax(500)
            )
            .force('center', d3.forceCenter(centerX, centerY).strength(0.02)) // ✅ Very weak center
            .force('collide', d3.forceCollide()
                .radius((d: any) => {
                    return d.type === 'user' ? 55 : 32
                })
                .strength(0.5) // ✅ Weaker collision
            )

        // ✅ Slower settling
        simulation.alphaDecay(0.02)

        simulationRef.current = simulation

        // ==================== DRAW LINKS ====================
        const link = svg.append('g')
            .attr('stroke', '#444444')
            .attr('stroke-opacity', 0.5)
            .selectAll('line')
            .data(edges)
            .join('line')
            .attr('stroke-width', (d: any) => {
                const weight = d.weight || 0.5
                return Math.max(2, weight * 2)
            })

        // ==================== DRAW NODES ====================
        const node = svg.append('g')
            .selectAll('circle')
            .data(nodes)
            .join('circle')
            .attr('r', (d: any) => {
                return d.type === 'user' ? 50 : 28
            })
            .attr('fill', (d: any) => {
                if (d.type === 'user') return '#e8dcc4'
                if (d.confidence > 0.9) return '#22c55e'
                if (d.confidence > 0.7) return '#eab308'
                if (d.confidence > 0.5) return '#f97316'
                return '#ef4444'
            })
            .attr('stroke', 'rgba(232, 220, 196, 0.3)')
            .attr('stroke-width', 2)
            .style('cursor', 'grab')
            .on('mouseenter', (e: any, d: any) => {
                // ✅ Highlight on hover (don't freeze)
                node.attr('stroke', (n: any) => n.id === d.id ? '#ffffff' : 'rgba(232, 220, 196, 0.3)')
                    .attr('stroke-width', (n: any) => n.id === d.id ? 4 : 2)

                // ✅ Only highlight DIRECT connections
                link.attr('stroke', (l: any) => {
                    const sourceId = typeof l.source === 'object' ? l.source.id : l.source
                    const targetId = typeof l.target === 'object' ? l.target.id : l.target
                    return sourceId === d.id || targetId === d.id ? '#e8dcc4' : '#444444'
                })
                    .attr('stroke-opacity', (l: any) => {
                        const sourceId = typeof l.source === 'object' ? l.source.id : l.source
                        const targetId = typeof l.target === 'object' ? l.target.id : l.target
                        return sourceId === d.id || targetId === d.id ? 1 : 0.3
                    })
                    .attr('stroke-width', (l: any) => {
                        const sourceId = typeof l.source === 'object' ? l.source.id : l.source
                        const targetId = typeof l.target === 'object' ? l.target.id : l.target
                        return sourceId === d.id || targetId === d.id ? 4 : 2
                    })
            })
            .on('mouseleave', (e: any, d: any) => {
                // Reset highlighting
                node.attr('stroke', 'rgba(232, 220, 196, 0.3)')
                    .attr('stroke-width', 2)

                link.attr('stroke', '#444444')
                    .attr('stroke-opacity', 0.5)
                    .attr('stroke-width', (d: any) => {
                        const weight = d.weight || 0.5
                        return Math.max(2, weight * 2)
                    })
            })
            .on('click', (e: any, d: any) => {
                setSelectedNode(d)
                if (d.type === 'profile' && d.url) {
                    window.open(d.url, '_blank')
                }
            })
            .call(drag(simulation) as any)

        // ==================== DRAW LABELS ====================
        const label = svg.append('g')
            .selectAll('text')
            .data(nodes)
            .join('text')
            .attr('text-anchor', 'middle')
            .attr('dominant-baseline', 'central')
            .attr('font-size', (d: any) => d.type === 'user' ? '15px' : '11px')
            .attr('fill', '#ffffff')
            .attr('font-weight', (d: any) => d.type === 'user' ? '700' : '600')
            .attr('pointer-events', 'none')
            .style('text-shadow', '0 0 6px rgba(0,0,0,0.95)')
            .text((d: any) => {
                if (d.type === 'user') {
                    return d.label
                } else {
                    return d.label.substring(0, 13)
                }
            })

        // ==================== SIMULATION UPDATE ====================
        simulation.on('tick', () => {
            link
                .attr('x1', (d: any) => d.source.x)
                .attr('y1', (d: any) => d.source.y)
                .attr('x2', (d: any) => d.target.x)
                .attr('y2', (d: any) => d.target.y)

            node
                .attr('cx', (d: any) => d.x)
                .attr('cy', (d: any) => d.y)

            label
                .attr('x', (d: any) => d.x)
                .attr('y', (d: any) => d.y)
        })

        // ==================== DRAG BEHAVIOR ====================
        function drag(simulation: any) {
            function dragstarted(event: any, d: any) {
                if (!event.active) simulation.alphaTarget(0.3).restart()
                d.fx = d.x
                d.fy = d.y
            }

            function dragged(event: any, d: any) {
                d.fx = event.x
                d.fy = event.y
            }

            function dragended(event: any, d: any) {
                // ✅ Don't re-fix position - let it float
                if (!event.active) simulation.alphaTarget(0.02)
                d.fx = null
                d.fy = null
            }

            return d3.drag()
                .on('start', dragstarted)
                .on('drag', dragged)
                .on('end', dragended)
        }

        // ==================== ZOOM BEHAVIOR ====================
        const zoom = d3.zoom()
            .on('zoom', (event: any) => {
                svg.selectAll('g').attr('transform', event.transform)
            })

        svg.call(zoom as any)

        return () => {
            simulation.stop()
        }
    }, [profiles, searchUsername])

    return (
        <div style={styles.container}>
            <div style={styles.header}>
                <h2 style={styles.title}>🌐 Network Visualization</h2>
                <p style={styles.subtitle}>
                    {searchUsername} across {profiles.length} platforms
                </p>
            </div>

            <div ref={containerRef} style={styles.graphContainer}>
                <svg ref={svgRef} style={styles.svg} />
            </div>

            {/* Legend */}
            <div style={styles.legend}>
                <div style={styles.legendItem}>
                    <div style={{ ...styles.legendColor, backgroundColor: '#e8dcc4' }} />
                    <span>Central Identity (@{searchUsername})</span>
                </div>
                <div style={styles.legendItem}>
                    <div style={{ ...styles.legendColor, backgroundColor: '#22c55e' }} />
                    <span>High Confidence ({`>`}90%)</span>
                </div>
                <div style={styles.legendItem}>
                    <div style={{ ...styles.legendColor, backgroundColor: '#eab308' }} />
                    <span>Medium (60-90%)</span>
                </div>
                <div style={styles.legendItem}>
                    <div style={{ ...styles.legendColor, backgroundColor: '#f97316' }} />
                    <span>Low (30-60%)</span>
                </div>
                <div style={styles.legendItem}>
                    <div style={{ ...styles.legendColor, backgroundColor: '#ef4444' }} />
                    <span>Weak ({`<`}30%)</span>
                </div>
            </div>

            {/* Selected Node Info */}
            {selectedNode && selectedNode.type === 'profile' && (
                <div style={styles.infoBox}>
                    <div style={styles.infoHeader}>
                        <div>
                            <h3 style={styles.infoTitle}>{selectedNode.label}</h3>
                            <p style={styles.infoPlatform}>{selectedNode.username}</p>
                        </div>
                        <button
                            onClick={() => setSelectedNode(null)}
                            style={styles.closeBtn}
                        >
                            ✕
                        </button>
                    </div>
                    <div style={styles.infoContent}>
                        <p>
                            <strong>Confidence:</strong> {Math.round((selectedNode.confidence || 0) * 100)}%
                        </p>
                        <a href={selectedNode.url} target="_blank" rel="noopener noreferrer" style={styles.visitLink}>
                            Visit on {selectedNode.label} →
                        </a>
                    </div>
                </div>
            )}

            <div style={styles.hint}>
                💡 Drag nodes freely • Hover for connections • Scroll to zoom • Click to visit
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
    header: {
        marginBottom: '24px',
    },
    title: {
        fontSize: '20px',
        fontWeight: 700,
        color: '#ffffff',
        marginBottom: '4px',
    },
    subtitle: {
        fontSize: '13px',
        color: 'rgba(255, 255, 255, 0.6)',
        margin: 0,
    },
    graphContainer: {
        width: '100%',
        minHeight: '600px',
        backgroundColor: '#0a0a0a',
        border: '1px solid #333333',
        borderRadius: '4px',
        overflow: 'hidden' as const,
        marginBottom: '20px',
    },
    svg: {
        width: '100%',
        height: '100%',
    },
    legend: {
        display: 'grid' as const,
        gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
        gap: '12px',
        padding: '16px',
        backgroundColor: '#0a0a0a',
        borderRadius: '4px',
        marginBottom: '16px',
    },
    legendItem: {
        display: 'flex' as const,
        alignItems: 'center' as const,
        gap: '8px',
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.7)',
    },
    legendColor: {
        width: '16px',
        height: '16px',
        borderRadius: '50%',
        flexShrink: 0,
    },
    infoBox: {
        backgroundColor: '#0a0a0a',
        border: '2px solid #e8dcc4',
        borderRadius: '4px',
        padding: '16px',
        marginBottom: '16px',
    },
    infoHeader: {
        display: 'flex' as const,
        justifyContent: 'space-between' as const,
        alignItems: 'flex-start' as const,
        marginBottom: '12px',
    },
    infoTitle: {
        fontSize: '16px',
        fontWeight: 700,
        color: '#e8dcc4',
        margin: '0 0 4px 0',
    },
    infoPlatform: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.6)',
        margin: 0,
    },
    closeBtn: {
        backgroundColor: 'transparent',
        border: '1px solid #ef4444',
        color: '#ef4444',
        width: '24px',
        height: '24px',
        borderRadius: '3px',
        cursor: 'pointer',
        fontSize: '14px',
    },
    infoContent: {
        fontSize: '13px',
        color: 'rgba(255, 255, 255, 0.8)',
    },
    visitLink: {
        color: '#e8dcc4',
        textDecoration: 'none',
        fontWeight: 600,
        marginTop: '8px',
        display: 'inline-block' as const,
    },
    hint: {
        fontSize: '12px',
        color: 'rgba(255, 255, 255, 0.5)',
        textAlign: 'center' as const,
    },
}

export default NetworkGraphVisualization