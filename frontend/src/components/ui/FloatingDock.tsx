import React, { useRef, useState } from 'react'
import { motion } from 'framer-motion'
import clsx from 'clsx'

interface DockItem {
    title: string
    icon: string
    href?: string
    onClick?: () => void
}

interface FloatingDockProps {
    items: DockItem[]
    desktopClassName?: string
    mobileClassName?: string
}

export const FloatingDock: React.FC<FloatingDockProps> = ({
    items,
    desktopClassName,
    mobileClassName,
}) => {
    const mouseX = useRef(0)
    const [hoveredIndex, setHoveredIndex] = useState<number | null>(null)

    const handleMouseMove = (e: React.MouseEvent) => {
        const rect = e.currentTarget.getBoundingClientRect()
        mouseX.current = e.clientX - rect.left
    }

    const distance = (index: number) => {
        if (hoveredIndex === null) return 1
        return Math.abs(index - hoveredIndex) * 40 + 1
    }

    const getScale = (index: number) => {
        if (hoveredIndex === null) return 1
        const dist = Math.abs(index - hoveredIndex)
        if (dist === 0) return 1.5
        if (dist === 1) return 1.2
        return 1
    }

    return (
        <>
            {/* Desktop Dock */}
            <motion.div
                onMouseMove={handleMouseMove}
                onMouseLeave={() => setHoveredIndex(null)}
                className={clsx(
                    'hidden md:flex fixed bottom-10 left-1/2 -translate-x-1/2 gap-4 px-8 py-4 rounded-full bg-gradient-to-r from-black via-black to-black border border-white/10 backdrop-blur-md shadow-2xl z-50',
                    desktopClassName
                )}
                style={{
                    boxShadow: '0 0 30px rgba(232, 220, 196, 0.2)',
                }}
            >
                {items.map((item, index) => (
                    <DockItem
                        key={`dock-${index}`}
                        item={item}
                        index={index}
                        mouseX={mouseX}
                        isHovered={hoveredIndex === index}
                        onHover={() => setHoveredIndex(index)}
                        scale={getScale(index)}
                    />
                ))}
            </motion.div>

            {/* Mobile Dock */}
            <motion.div
                className={clsx(
                    'md:hidden fixed bottom-5 left-1/2 -translate-x-1/2 gap-3 px-6 py-3 rounded-full bg-gradient-to-r from-black via-black to-black border border-white/10 backdrop-blur-md shadow-2xl z-50 flex',
                    mobileClassName
                )}
                style={{
                    boxShadow: '0 0 30px rgba(232, 220, 196, 0.2)',
                }}
            >
                {items.map((item, index) => (
                    <DockItem
                        key={`mobile-dock-${index}`}
                        item={item}
                        index={index}
                        mouseX={mouseX}
                        isHovered={hoveredIndex === index}
                        onHover={() => setHoveredIndex(index)}
                        scale={1}
                        isMobile
                    />
                ))}
            </motion.div>
        </>
    )
}

interface DockItemProps {
    item: DockItem
    index: number
    mouseX: React.MutableRefObject<number>
    isHovered: boolean
    onHover: () => void
    scale: number
    isMobile?: boolean
}

const DockItem: React.FC<DockItemProps> = ({
    item,
    index,
    isHovered,
    onHover,
    scale,
    isMobile,
}) => {
    return (
        <motion.div
            key={`dock-icon-${index}`}
            onMouseEnter={onHover}
            whileHover={{ y: -10 }}
            whileTap={{ scale: 0.95 }}
            className="relative"
        >
            <motion.button
                onClick={item.onClick}
                className={clsx(
                    'h-10 w-10 rounded-full bg-gradient-to-b from-white/20 to-white/5 flex items-center justify-center backdrop-blur-md border border-white/20 hover:border-white/40 transition-all duration-300',
                    isHovered && 'bg-gradient-to-b from-white/30 to-white/10 border-white/40'
                )}
                style={{
                    scale: isMobile ? 1 : scale,
                    transition: 'all 0.3s ease-out',
                }}
                title={item.title}
            >
                <span className="text-lg">{item.icon}</span>
            </motion.button>

            {/* Tooltip */}
            <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={isHovered ? { opacity: 1, y: 0 } : { opacity: 0, y: 10 }}
                transition={{ duration: 0.2 }}
                className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1 bg-white/10 backdrop-blur-md border border-white/20 rounded text-white text-xs whitespace-nowrap pointer-events-none"
            >
                {item.title}
            </motion.div>
        </motion.div>
    )
}