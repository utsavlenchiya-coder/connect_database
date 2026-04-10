"use client"

import React, { useRef, useEffect, useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Network } from 'vis-network/standalone'
import { DataSet } from 'vis-data'
import { ZoomIn, ZoomOut, Maximize2, Network as NetworkIcon, Minimize2, X } from "lucide-react"

/**
 * Neo4jGraphVisualization Component
 * 
 * A professional Neo4j graph visualization component that mimics Neo4j Desktop's appearance.
 * Features:
 * - Neo4j Desktop-like styling with circular nodes and curved edges
 * - Color-coded nodes by label with beautiful gradients
 * - Relationship labels showing connection types
 * - Interactive dragging, zooming, and panning
 * - Node details on click
 * - Physics-based layout similar to Neo4j Browser
 * - Fullscreen mode
 * 
 * This component provides the same visual experience as Neo4j Desktop/Browser,
 * making it familiar and intuitive for Neo4j users.
 */

interface GraphNode {
  id: string
  label: string
  properties: Record<string, any>
  labels: string[]
}

interface GraphRelationship {
  id: string
  source: string
  target: string
  type: string
  properties: Record<string, any>
}

interface GraphData {
  nodes: GraphNode[]
  relationships: GraphRelationship[]
  has_graph: boolean
}

interface Neo4jGraphVisualizationProps {
  readonly graphData: GraphData
  readonly currentConnectionData?: any
  readonly onExpandNode?: (nodeId: string, connection: any) => Promise<GraphData | null>
}

export function Neo4jGraphVisualization({ graphData, currentConnectionData, onExpandNode }: Neo4jGraphVisualizationProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const networkRef = useRef<Network | null>(null)
  const [selectedNode, setSelectedNode] = useState<any>(null)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const [internalGraph, setInternalGraph] = useState<GraphData>(graphData)
  // Track what each node expanded so we can collapse on second double-click
  const expandedByNodeRef = useRef(new Map<string, { nodes: Set<string>, relationships: Set<string> }>())
  // Track base graph ids to avoid deleting original items
  const baseNodeIdsRef = useRef<Set<string>>(new Set(graphData.nodes.map(n => String(n.id))))
  const baseRelIdsRef = useRef<Set<string>>(new Set(graphData.relationships.map(r => String(r.id))))
  const [stats, setStats] = useState({
    nodes: 0,
    relationships: 0,
    labels: new Set<string>()
  })

  // Neo4j Desktop color palette
  const neo4jColors: Record<string, { background: string; border: string; highlight: string }> = {
    'PLAYER': { 
      background: '#4CAF50', 
      border: '#388E3C',
      highlight: '#81C784'
    },
    'COACH': { 
      background: '#FF9800', 
      border: '#F57C00',
      highlight: '#FFB74D'
    },
    'TEAM': { 
      background: '#2196F3', 
      border: '#1976D2',
      highlight: '#64B5F6'
    },
    'Person': { 
      background: '#FFD700', 
      border: '#FFA500',
      highlight: '#FFE55C'
    },
    'Company': { 
      background: '#68BDF6', 
      border: '#5AA1DB',
      highlight: '#9AD4FF'
    },
    'Product': { 
      background: '#6DCE9E', 
      border: '#60B58A',
      highlight: '#A0E6C8'
    },
    'Location': { 
      background: '#DE9BF9', 
      border: '#C181E8',
      highlight: '#EECCFF'
    },
    'Event': { 
      background: '#FB95AF', 
      border: '#E8829C',
      highlight: '#FFC5D5'
    },
    'User': {
      background: '#FF6B6B',
      border: '#E55454',
      highlight: '#FF9F9F'
    },
    'default': { 
      background: '#A5ABB6', 
      border: '#8E939E',
      highlight: '#C5CBDB'
    }
  }

  const getNodeColor = (labels: string[]) => {
    const primaryLabel = labels[0] || 'default'
    return neo4jColors[primaryLabel] || neo4jColors['default']
  }

  const formatNodeLabel = (node: GraphNode) => {
    // Try to find a name/title property - check more common property names
    const nameProps = ['name', 'title', 'label', 'id', 'firstName', 'lastName', 'fullName', 'playerName', 'coachName', 'teamName', 'description', 'value', 'text']
    
    for (const prop of nameProps) {
      if (node.properties[prop] && String(node.properties[prop]).trim()) {
        return String(node.properties[prop]).trim()
      }
    }
    
    // If no name property found, try to use the first non-empty property value
    const properties = Object.entries(node.properties)
    for (const [key, value] of properties) {
      if (value && String(value).trim() && !key.toLowerCase().includes('id')) {
        return String(value).trim()
      }
    }
    
    // Last resort: use label or node ID
    return node.labels[0] || `Node ${node.id}`
  }

  // Helper function to prepare vis.js node
  const prepareVisNode = (node: any) => {
    const colors = getNodeColor(node.labels)
    const label = formatNodeLabel(node)
    
    return {
      id: node.id,
      label: label,
      shape: 'dot',
      size: 30,
      color: {
        background: colors.background,
        border: colors.border,
        highlight: {
          background: colors.highlight,
          border: colors.border
        },
        hover: {
          background: colors.highlight,
          border: colors.border
        }
      },
      font: {
        size: 14,
        color: '#1e293b',
        face: 'Arial',
        bold: {
          color: '#0f172a'
        },
        strokeWidth: 2,
        strokeColor: '#ffffff'
      },
      borderWidth: 3,
      borderWidthSelected: 4,
      shadow: {
        enabled: true,
        color: 'rgba(0,0,0,0.2)',
        size: 10,
        x: 3,
        y: 3
      },
      originalNode: node
    }
  }

  // Helper function to prepare vis.js edge
  const prepareVisEdge = (rel: any) => ({
    id: rel.id,
    from: rel.source,
    to: rel.target,
    label: rel.type,
    arrows: {
      to: {
        enabled: true,
        scaleFactor: 1.2,
        type: 'arrow'
      }
    },
    color: {
      color: '#64748b',
      highlight: '#475569',
      hover: '#334155',
      inherit: false
    },
    width: 2,
    smooth: {
      enabled: true,
      type: 'curvedCW',
      roundness: 0.2
    },
    font: {
      size: 11,
      color: '#1e293b',
      background: 'rgba(255,255,255,0.95)',
      strokeWidth: 1,
      strokeColor: '#ffffff',
      align: 'top'
    },
    originalRel: rel
  })

  // Helper function to calculate graph stats
  const calculateGraphStats = (graph: GraphData) => {
    const labels = new Set<string>(graph.nodes.flatMap((n) => n.labels))
    return {
      nodes: graph.nodes.length,
      relationships: graph.relationships.length,
      labels: labels
    }
  }

  // Keep internal graph synced with prop when parent graph changes
  useEffect(() => {
    setInternalGraph(graphData)
    // Reset base ids and expansion tracking when parent graph changes
    baseNodeIdsRef.current = new Set(graphData.nodes.map(n => String(n.id)))
    baseRelIdsRef.current = new Set(graphData.relationships.map(r => String(r.id)))
    expandedByNodeRef.current.clear()
  }, [graphData])

  useEffect(() => {
    if (!containerRef.current || !internalGraph) return

    // Calculate stats
    setStats(calculateGraphStats(internalGraph))

    // Prepare nodes for vis.js with Neo4j Desktop styling
    const visNodes = new DataSet(internalGraph.nodes.map(prepareVisNode))

    // Prepare edges for vis.js with Neo4j Desktop styling
    const visEdges = new DataSet(internalGraph.relationships.map(prepareVisEdge))

    // Network options matching Neo4j Desktop appearance
    const options = {
      nodes: {
        shape: 'dot',
        font: {
          size: 14,
          color: '#1e293b',
          face: 'Arial',
          bold: {
            color: '#0f172a'
          },
          strokeWidth: 2,
          strokeColor: '#ffffff',
          align: 'center'
        },
        scaling: {
          min: 25,
          max: 45,
          label: {
            min: 14,
            max: 18,
            drawThreshold: 0, // Always show labels
            maxVisible: 10000 // Allow more labels to be visible
          }
        },
        labelHighlightBold: true
      },
      edges: {
        width: 2,
        selectionWidth: 3,
        hoverWidth: 3
      },
      physics: {
        enabled: true,
        barnesHut: {
          gravitationalConstant: -8000,
          centralGravity: 0.3,
          springLength: 150,
          springConstant: 0.04,
          damping: 0.09,
          avoidOverlap: 0.5
        },
        stabilization: {
          enabled: true,
          iterations: 200,
          updateInterval: 25
        }
      },
      interaction: {
        hover: true,
        tooltipDelay: 100,
        hideEdgesOnDrag: false,
        hideEdgesOnZoom: false,
        navigationButtons: false,
        keyboard: {
          enabled: true,
          speed: { x: 10, y: 10, zoom: 0.02 }
        }
      },
      layout: {
        improvedLayout: true,
        randomSeed: 42
      }
    }

    // Create network
    const network = new Network(
      containerRef.current,
      { nodes: visNodes, edges: visEdges },
      options
    )

    // Event listeners
    network.on('selectNode', (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0]
        const node = internalGraph.nodes.find(n => n.id === nodeId)
        setSelectedNode(node)
      }
    })

    network.on('deselectNode', () => {
      setSelectedNode(null)
    })

    // Double-click to expand/collapse relationships (like Neo4j Desktop)
    network.on('doubleClick', async (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0]
        const clickedNode = internalGraph.nodes.find(n => n.id === nodeId)
        
        if (clickedNode && currentConnectionData && onExpandNode) {
          console.log(`🔍 Double-clicked node ${nodeId} (${clickedNode.labels.join(', ')}) - Attempting to expand relationships...`)
          
          // Visual feedback: briefly highlight the node
          network.selectNodes([nodeId])
          
          try {
            // If this node was already expanded, collapse its expansions instead
            const expandedEntry = expandedByNodeRef.current.get(String(nodeId))
            if (expandedEntry && (expandedEntry.nodes.size > 0 || expandedEntry.relationships.size > 0)) {
              const keepRelationships = internalGraph.relationships.filter(rel => !expandedEntry.relationships.has(String(rel.id)))
              // Determine nodes to keep: all nodes not in expanded set OR nodes that are still connected by remaining relationships OR base nodes
              const stillConnectedIds = new Set<string>()
              for (const rel of keepRelationships) {
                stillConnectedIds.add(String(rel.source))
                stillConnectedIds.add(String(rel.target))
              }
              const keepNodes = internalGraph.nodes.filter(node => {
                const idStr = String(node.id)
                if (baseNodeIdsRef.current.has(idStr)) return true
                if (!expandedEntry.nodes.has(idStr)) return true
                // Remove only if it was introduced by this node's expansion and is now disconnected
                return stillConnectedIds.has(idStr)
              })
              const collapsed: GraphData = {
                nodes: keepNodes,
                relationships: keepRelationships,
                has_graph: true
              }
              // Clear record for this node
              expandedByNodeRef.current.delete(String(nodeId))
              setInternalGraph(collapsed)

              // Update vis data
              const newVisNodes = new DataSet(
                collapsed.nodes.map(node => {
                  const colors = getNodeColor(node.labels)
                  const label = formatNodeLabel(node)
                  return {
                    id: node.id,
                    label: label,
                    shape: 'dot',
                    size: 25,
                    color: {
                      background: colors.background,
                      border: colors.border,
                      highlight: {
                        background: colors.highlight,
                        border: colors.border
                      },
                      hover: {
                        background: colors.highlight,
                        border: colors.border
                      }
                    },
                    font: {
                      size: 12,
                      color: '#1e293b',
                      face: 'Arial',
                      bold: { color: '#0f172a' },
                      strokeWidth: 2,
                      strokeColor: '#ffffff'
                    },
                    borderWidth: 3,
                    borderWidthSelected: 4,
                    shadow: { enabled: true, color: 'rgba(0,0,0,0.2)', size: 10, x: 3, y: 3 },
                    originalNode: node
                  }
                })
              )
              const newVisEdges = new DataSet(
                collapsed.relationships.map(rel => ({
                  id: rel.id,
                  from: rel.source,
                  to: rel.target,
                  label: rel.type,
                  arrows: { to: { enabled: true, scaleFactor: 1.2, type: 'arrow' } },
                  color: { color: '#64748b', highlight: '#475569', hover: '#334155', inherit: false },
                  width: 2,
                  smooth: { enabled: true, type: 'curvedCW', roundness: 0.2 },
                  font: { size: 11, color: '#1e293b', background: 'rgba(255,255,255,0.95)', strokeWidth: 1, strokeColor: '#ffffff', align: 'top' },
                  originalRel: rel
                }))
              )
              network.setData({ nodes: newVisNodes, edges: newVisEdges })
              network.fit({ animation: { duration: 600, easingFunction: 'easeInOutQuad' } })

              // Update stats
              const updatedLabels = new Set(collapsed.nodes.flatMap(n => n.labels))
              setStats({ nodes: collapsed.nodes.length, relationships: collapsed.relationships.length, labels: updatedLabels })
              return
            }
            const expandedData = await onExpandNode(nodeId, currentConnectionData)
            if (expandedData && expandedData.nodes.length > 0) {
              console.log('✅ Expanded data received:', expandedData)
              
              // Create a Set of visible node IDs for fast lookup
              const visibleNodeIds = new Set(internalGraph.nodes.map(n => String(n.id)))
              
              // Filter relationships to only include those where BOTH source and target nodes are visible
              // This ensures we only show relationships between nodes that are already in the graph view
              const filteredRelationships = expandedData.relationships.filter(
                (rel: any) => {
                  const sourceExists = visibleNodeIds.has(String(rel.source))
                  const targetExists = visibleNodeIds.has(String(rel.target))
                  return sourceExists && targetExists
                }
              )
              
              // Log how many relationships were filtered out (connecting to non-visible nodes)
              const filteredOutCount = expandedData.relationships.length - filteredRelationships.length
              if (filteredOutCount > 0) {
                console.log(`ℹ️ Filtered out ${filteredOutCount} relationship(s) connecting to nodes not visible in current graph view`)
              }
              
              // Only add relationships that don't already exist and connect visible nodes
              const newRelationships = filteredRelationships.filter(
                (newRel: any) => !internalGraph.relationships.some(existingRel => existingRel.id === newRel.id)
              )
              
              // Don't add any new nodes - we only want to show relationships between existing visible nodes
              const newNodes: any[] = []
              
              if (newNodes.length > 0 || newRelationships.length > 0) {
                // Update the graph data
                const updatedGraphData: GraphData = {
                  ...internalGraph,
                  nodes: [...internalGraph.nodes, ...newNodes],
                  relationships: [...internalGraph.relationships, ...newRelationships],
                  has_graph: true
                }
                setInternalGraph(updatedGraphData)

                // Record that this node expanded these items
                const record = expandedByNodeRef.current.get(String(nodeId)) || { nodes: new Set<string>(), relationships: new Set<string>() }
                newNodes.forEach(n => record.nodes.add(String(n.id)))
                newRelationships.forEach(r => record.relationships.add(String(r.id)))
                expandedByNodeRef.current.set(String(nodeId), record)
                
                // Force re-render with new data
                const newVisNodes = new DataSet(
                  updatedGraphData.nodes.map(node => {
                    const colors = getNodeColor(node.labels)
                    const label = formatNodeLabel(node)
                    
                    return {
                      id: node.id,
                      label: label,
                      shape: 'dot',
                      size: 25,
                      color: {
                        background: colors.background,
                        border: colors.border,
                        highlight: {
                          background: colors.highlight,
                          border: colors.border
                        },
                        hover: {
                          background: colors.highlight,
                          border: colors.border
                        }
                      },
                      font: {
                        size: 12,
                        color: '#1e293b',
                        face: 'Arial',
                        bold: {
                          color: '#0f172a'
                        },
                        strokeWidth: 2,
                        strokeColor: '#ffffff'
                      },
                      borderWidth: 3,
                      borderWidthSelected: 4,
                      shadow: {
                        enabled: true,
                        color: 'rgba(0,0,0,0.2)',
                        size: 10,
                        x: 3,
                        y: 3
                      },
                      originalNode: node
                    }
                  })
                )

                const newVisEdges = new DataSet(
                  updatedGraphData.relationships.map(rel => ({
                    id: rel.id,
                    from: rel.source,
                    to: rel.target,
                    label: rel.type,
                    arrows: {
                      to: {
                        enabled: true,
                        scaleFactor: 1.2,
                        type: 'arrow'
                      }
                    },
                    color: {
                      color: '#64748b',
                      highlight: '#475569',
                      hover: '#334155',
                      inherit: false
                    },
                    width: 2,
                    smooth: {
                      enabled: true,
                      type: 'curvedCW',
                      roundness: 0.2
                    },
                    font: {
                      size: 11,
                      color: '#1e293b',
                      background: 'rgba(255,255,255,0.95)',
                      strokeWidth: 1,
                      strokeColor: '#ffffff',
                      align: 'top'
                    },
                    originalRel: rel
                  }))
                )

                // Update the network with new data
                network.setData({ nodes: newVisNodes, edges: newVisEdges })
                
                // Fit to show all nodes
                network.fit({
                  animation: {
                    duration: 1000,
                    easingFunction: 'easeInOutQuad'
                  }
                })
                // Update stats to reflect newly added content
                const updatedLabels = new Set(updatedGraphData.nodes.flatMap(n => n.labels))
                setStats({
                  nodes: updatedGraphData.nodes.length,
                  relationships: updatedGraphData.relationships.length,
                  labels: updatedLabels
                })
                
                console.log(`✅ Added ${newRelationships.length} new relationships between visible nodes`)
              } else {
                console.log('ℹ️ No new relationships found between visible nodes for this node.')
                alert(`No relationships found between visible nodes for ${formatNodeLabel(clickedNode)}.`)
              }
            } else {
              console.log('ℹ️ No expansion data received.')
              alert(`No relationships found for ${formatNodeLabel(clickedNode)}.`)
            }
          } catch (error) {
            console.error('❌ Error expanding node:', error)
            let errorMessage = 'Unknown error'
            if (error instanceof Error) errorMessage = error.message
            else {
              try { errorMessage = JSON.stringify(error) } catch {}
            }
            alert(`Failed to expand node ${formatNodeLabel(clickedNode)}. Error: ${errorMessage}`)
          } finally {
            // Clear selection after a brief moment
            setTimeout(() => {
              if (networkRef.current) {
                networkRef.current.unselectAll()
              }
            }, 1000)
          }
        } else if (clickedNode) {
          // Fallback to informative message if no expansion function available
          const nodeName = formatNodeLabel(clickedNode)
          const nodeType = clickedNode.labels.join(', ')
          const expansionMessage = `🔗 Expanding ${nodeType}: ${nodeName}\n\nIn Neo4j Desktop, this would:\n• Show all connected nodes\n• Display relationship types\n• Expand the graph dynamically\n\nTry queries like:\n• "Show all players and their teams"\n• "Show relationships for ${nodeName}"`
          alert(expansionMessage)
        }
      }
    })

    // Fit network after stabilization
    network.once('stabilizationIterationsDone', () => {
      network.fit({
        animation: {
          duration: 1000,
          easingFunction: 'easeInOutQuad'
        }
      })
    })

    networkRef.current = network

    return () => {
      if (networkRef.current) {
        networkRef.current.destroy()
        networkRef.current = null
      }
    }
  }, [internalGraph])

  const handleZoomIn = () => {
    if (networkRef.current) {
      const scale = networkRef.current.getScale()
      networkRef.current.moveTo({
        scale: scale * 1.2,
        animation: { duration: 300, easingFunction: 'easeInOutQuad' }
      })
    }
  }

  const handleZoomOut = () => {
    if (networkRef.current) {
      const scale = networkRef.current.getScale()
      networkRef.current.moveTo({
        scale: scale / 1.2,
        animation: { duration: 300, easingFunction: 'easeInOutQuad' }
      })
    }
  }

  const handleFitToScreen = () => {
    if (networkRef.current) {
      networkRef.current.fit({
        animation: { duration: 500, easingFunction: 'easeInOutQuad' }
      })
    }
  }

  const toggleFullscreen = () => {
    setIsFullscreen(!isFullscreen)
  }

  return (
    <Card className={`bg-white backdrop-blur-xl border-slate-200 shadow-xl transition-all duration-300 ${
      isFullscreen ? 'fixed inset-4 z-50' : ''
    }`}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg flex items-center justify-center">
              <NetworkIcon className="h-6 w-6 text-white" />
            </div>
            <div>
              <CardTitle className="text-xl font-bold text-slate-900">
                Neo4j Graph Visualization
              </CardTitle>
              <p className="text-xs text-slate-600 mt-1">Interactive graph explorer</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="bg-blue-50 text-blue-700 border-blue-300">
              <div className="w-2 h-2 rounded-full bg-blue-500 mr-2 animate-pulse" />
              {stats.nodes} nodes
            </Badge>
            <Badge variant="outline" className="bg-green-50 text-green-700 border-green-300">
              <div className="w-2 h-2 rounded-full bg-green-500 mr-2 animate-pulse" />
              {stats.relationships} relationships
            </Badge>
            <Badge variant="outline" className="bg-purple-50 text-purple-700 border-purple-300">
              {stats.labels.size} labels
            </Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Graph Controls */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Button
              onClick={handleZoomIn}
              size="sm"
              variant="outline"
              className="bg-white hover:bg-slate-50 text-slate-700 border-slate-300"
            >
              <ZoomIn className="h-4 w-4" />
            </Button>
            <Button
              onClick={handleZoomOut}
              size="sm"
              variant="outline"
              className="bg-white hover:bg-slate-50 text-slate-700 border-slate-300"
            >
              <ZoomOut className="h-4 w-4" />
            </Button>
            <Button
              onClick={handleFitToScreen}
              size="sm"
              variant="outline"
              className="bg-white hover:bg-slate-50 text-slate-700 border-slate-300"
            >
              <Maximize2 className="h-4 w-4 mr-2" />
              Fit
            </Button>
          </div>
          <Button
            onClick={toggleFullscreen}
            size="sm"
            variant="outline"
            className="bg-blue-50 hover:bg-blue-100 text-blue-700 border-blue-300"
          >
            {isFullscreen ? (
              <>
                <Minimize2 className="h-4 w-4 mr-2" />
                Exit Fullscreen
              </>
            ) : (
              <>
                <Maximize2 className="h-4 w-4 mr-2" />
                Fullscreen
              </>
            )}
          </Button>
        </div>

        {/* Graph Container */}
        <div className="relative">
          <div 
            ref={containerRef}
            className={`rounded-xl border-2 border-slate-300 bg-white overflow-hidden shadow-2xl ${
              isFullscreen ? 'h-[calc(100vh-250px)]' : 'h-[600px]'
            }`}
            style={{ 
              background: 'linear-gradient(135deg, #ffffff 0%, #f8fafc 40%, #f1f5f9 100%)'
            }}
          />
          
          {/* Legend - Positioned at top right of graph canvas */}
          <div className="absolute top-3 right-3 z-10 p-3 bg-white/95 backdrop-blur-sm rounded-lg border border-slate-300 shadow-lg">
            <h4 className="text-xs font-semibold text-slate-700 mb-2 flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-blue-500" />
              Node Labels
            </h4>
            <div className="flex flex-col gap-2">
              {Array.from(stats.labels).map(label => {
                const colors = getNodeColor([label])
                return (
                  <div key={label} className="flex items-center gap-2">
                    <div 
                      className="w-3 h-3 rounded-full border border-slate-400 shadow-sm" 
                      style={{ 
                        backgroundColor: colors.background,
                        borderColor: colors.border
                      }}
                    />
                    <span className="text-xs text-slate-700 font-medium">{label}</span>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Selected Node Details - Positioned at bottom right of graph canvas */}
          {selectedNode && (
            <div className="absolute bottom-3 right-3 z-10 w-[340px] max-w-[80vw] max-h-64 overflow-auto p-3 bg-white/95 backdrop-blur-sm rounded-lg border border-blue-400/40 shadow-xl">
              <div className="flex items-start gap-3">
                <div 
                  className="w-10 h-10 rounded-full flex items-center justify-center text-white font-bold text-base shadow-md"
                  style={{ 
                    background: getNodeColor(selectedNode.labels).background,
                    border: `3px solid ${getNodeColor(selectedNode.labels).border}`
                  }}
                >
                  {selectedNode.labels[0]?.charAt(0) || 'N'}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2">
                    <h4 className="text-sm font-semibold text-slate-900 truncate">
                      {formatNodeLabel(selectedNode)}
                    </h4>
                    <Badge className="bg-blue-50 text-blue-700 border-blue-300">
                      {selectedNode.labels.join(', ')}
                    </Badge>
                  </div>
                  <div className="grid grid-cols-1 gap-2">
                    {Object.entries(selectedNode.properties).map(([key, value]) => (
                      <div key={key} className="bg-slate-50 rounded px-2 py-2 border border-slate-200">
                        <span className="text-[10px] text-slate-500 font-semibold uppercase">{key}</span>
                        <p className="text-xs text-slate-800 mt-1 break-words">{String(value)}</p>
                      </div>
                    ))}
                  </div>
                </div>
                <button
                  aria-label="Close details"
                  className="ml-2 text-slate-500 hover:text-slate-700"
                  onClick={() => setSelectedNode(null)}
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Instructions */}
        <div className="p-3 bg-blue-50 rounded-lg border border-blue-200">
          <p className="text-xs text-slate-900">
            💡 <strong>Neo4j Desktop Controls:</strong> Click nodes for details • Drag to move • Scroll to zoom • <strong>Double-click to expand relationships</strong>
          </p>
          <p className="text-xs text-slate-900 mt-2">
            🔗 <strong>To see relationships:</strong> Try "Show all players and their teams" or "Show relationships between players and coaches"
          </p>
          <p className="text-xs text-slate-900 mt-1">
            ✨ <strong>Double-click any node</strong> to see Neo4j Desktop-style expansion suggestions!
          </p>
        </div>
      </CardContent>
    </Card>
  )
}

