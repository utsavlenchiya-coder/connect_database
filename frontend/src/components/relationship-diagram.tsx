"use client"

import React, { useCallback, useState, useEffect } from 'react'
import ReactFlow, {
  Node,
  Edge,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  MiniMap,
  BackgroundVariant,
  NodeTypes,
  MarkerType,
  useReactFlow,
  ReactFlowProvider,
} from 'reactflow'
import 'reactflow/dist/style.css'
import dagre from 'dagre'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Key, Link2, Search, X } from 'lucide-react'
import TableNode from '@/components/table-node'

interface DiagramData {
  nodes: Node[]
  edges: Edge[]
}

interface RelationshipDiagramProps {
  diagramData: DiagramData
  onNodeClick?: (nodeId: string) => void
}

const nodeTypes: NodeTypes = {
  tableNode: TableNode,
}

// Dagre layout function for optimal node positioning
const getLayoutedElements = (nodes: Node[], edges: Edge[]) => {
  const dagreGraph = new dagre.graphlib.Graph()
  dagreGraph.setDefaultEdgeLabel(() => ({}))
  
  // Configure graph layout for optimal spacing and minimal edge overlap
  dagreGraph.setGraph({
    rankdir: 'TB', // Top to Bottom
    align: 'UL', // Upper Left alignment
    nodesep: 220, // Increased horizontal spacing for edge clarity (was 180)
    ranksep: 300, // Increased vertical spacing to reduce crossings (was 250)
    ranker: 'network-simplex', // Better layout algorithm for hierarchical graphs
    marginx: 100,
    marginy: 100,
    edgesep: 80, // Increased space between edges to minimize overlap (was 50)
    acyclicer: 'greedy', // Handle cycles better
  })

  // Add nodes to dagre graph with proper dimensions
  nodes.forEach((node) => {
    dagreGraph.setNode(node.id, { 
      width: 300, // Increased from 280
      height: 280  // Increased from 250
    })
  })

  // Add edges to dagre graph
  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target)
  })

  // Calculate layout
  dagre.layout(dagreGraph)

  // Apply calculated positions to nodes
  const layoutedNodes = nodes.map((node) => {
    const nodeWithPosition = dagreGraph.node(node.id)
    
    return {
      ...node,
      position: {
        x: nodeWithPosition.x - 150, // Center the node (300/2)
        y: nodeWithPosition.y - 140, // Center the node (280/2)
      },
    }
  })

  return { nodes: layoutedNodes, edges }
}

// Inner diagram component that uses ReactFlow hooks
function DiagramContent({ diagramData, onNodeClick }: RelationshipDiagramProps) {
  const [selectedNode, setSelectedNode] = useState<string | null>(null)
  const [highlightedEdges, setHighlightedEdges] = useState<string[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [hoveredEdge, setHoveredEdge] = useState<any>(null)
  const { fitView } = useReactFlow()
  
  // Debug: Log diagram data to verify all nodes/edges are received
  useEffect(() => {
    console.log('📊 Diagram Data Received:', {
      nodes: diagramData.nodes.length,
      edges: diagramData.edges.length,
      nodeIds: diagramData.nodes.map(n => n.id),
      edgeIds: diagramData.edges.map(e => e.id)
    })
  }, [diagramData])
  
  // Apply Dagre layout to nodes
  const layouted = getLayoutedElements(diagramData.nodes, diagramData.edges)
  
  // Debug: Log layouted nodes to verify all are positioned
  useEffect(() => {
    console.log('📍 Layouted Nodes:', {
      count: layouted.nodes.length,
      positions: layouted.nodes.map(n => ({ id: n.id, x: n.position.x, y: n.position.y }))
    })
  }, [layouted])

  // Detect parallel edges (multiple edges between same source/target or to same target handle)
  const edgeGroups = new Map<string, Edge[]>()
  layouted.edges.forEach((edge) => {
    // Group by target handle (most common overlap scenario)
    const key = `${edge.target}-${edge.targetHandle || 'default'}`
    if (!edgeGroups.has(key)) {
      edgeGroups.set(key, [])
    }
    edgeGroups.get(key)!.push(edge)
  })

  // Process edges to add markers, colors, and prevent overlaps
  const processedEdges = layouted.edges.map((edge) => {
    const isHighlighted = highlightedEdges.includes(edge.id)
    const relationshipType = edge.data?.relationshipType || 'many_to_one'
    
    // Color coding based on relationship type
    let strokeColor = '#6b7280' // gray-500
    let strokeWidth = 2
    
    if (relationshipType === 'many_to_many') {
      strokeColor = '#8b5cf6' // purple-500
      strokeWidth = 3
    } else if (relationshipType === 'one_to_many') {
      strokeColor = '#3b82f6' // blue-500
      strokeWidth = 2
    } else {
      strokeColor = '#10b981' // green-500
      strokeWidth = 2
    }
    
    // Calculate offset for parallel edges
    const groupKey = `${edge.target}-${edge.targetHandle || 'default'}`
    const group = edgeGroups.get(groupKey) || []
    let edgeType: 'smoothstep' | 'step' | 'straight' = 'smoothstep'
    let strokeDasharray: string | undefined = undefined
    let zIndex = 1
    
    if (group.length > 1) {
      // Multiple edges to same target - apply visual distinction
      const index = group.findIndex((e) => e.id === edge.id)
      
      // Alternate between different styles to make overlaps visible
      if (index % 3 === 0) {
        edgeType = 'smoothstep'
        strokeDasharray = undefined // Solid line
        zIndex = 3
      } else if (index % 3 === 1) {
        edgeType = 'smoothstep'
        strokeDasharray = '8 4' // Dashed line
        strokeWidth = strokeWidth + 0.5
        zIndex = 2
      } else {
        edgeType = 'step' // Step line for third edge
        strokeDasharray = '4 2' // Small dashes
        strokeWidth = strokeWidth + 1
        zIndex = 1
      }
    }
    
    return {
      ...edge,
      type: edgeType,
      style: {
        ...edge.style,
        stroke: strokeColor,
        strokeWidth: isHighlighted ? strokeWidth + 2 : strokeWidth,
        opacity: selectedNode && !isHighlighted ? 0.3 : 1,
        strokeDasharray: strokeDasharray,
      },
      zIndex: isHighlighted ? 100 : zIndex,
      data: {
        ...edge.data,
        parallelIndex: group.length > 1 ? group.findIndex((e) => e.id === edge.id) : undefined,
        parallelCount: group.length,
      },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: strokeColor,
        width: 20,
        height: 20,
      },
      labelStyle: {
        fontSize: 11,
        fontWeight: isHighlighted ? 700 : 600,
        fill: strokeColor,
        fontFamily: 'monospace',
      },
      labelBgStyle: {
        fill: isHighlighted ? strokeColor : '#ffffff',
        fillOpacity: isHighlighted ? 0.95 : 0.9,
      },
      labelBgPadding: [10, 6] as [number, number],
      labelBgBorderRadius: 6,
      animated: isHighlighted || edge.animated,
      label: edge.data?.fullPath || edge.label, // Use full path if available
    }
  })

  // Update nodes with selection state and Dagre layout positions
  const processedNodes = layouted.nodes.map((node) => ({
    ...node,
    data: {
      ...node.data,
      selected: selectedNode === node.id,
    },
    style: {
      ...node.style,
      opacity: selectedNode && selectedNode !== node.id ? 0.5 : 1,
    },
  }))

  const [nodes, , onNodesChange] = useNodesState(processedNodes)
  const [edges, , onEdgesChange] = useEdgesState(processedEdges)
  
  // Auto-fit view when nodes or diagram data changes
  useEffect(() => {
    // Wait for ReactFlow to render nodes before fitting view
    const timer = setTimeout(() => {
      fitView({ 
        padding: 0.2, 
        duration: 500,
        minZoom: 0.1,
        maxZoom: 1.5
      })
    }, 200)
    
    return () => clearTimeout(timer)
  }, [fitView, diagramData.nodes.length, diagramData.edges.length, processedNodes.length])

  const handleNodeClick = useCallback(
    (_event: React.MouseEvent, node: Node) => {
      // Toggle selection
      if (selectedNode === node.id) {
        setSelectedNode(null)
        setHighlightedEdges([])
      } else {
        setSelectedNode(node.id)
        
        // Find all edges connected to this node
        const connectedEdges = diagramData.edges
          .filter((edge) => edge.source === node.id || edge.target === node.id)
          .map((edge) => edge.id)
        
        setHighlightedEdges(connectedEdges)
      }
      
      if (onNodeClick) {
        onNodeClick(node.id)
      }
    },
    [selectedNode, diagramData.edges, onNodeClick]
  )
  
  // Double-click on canvas to clear selection
  const handlePaneClick = useCallback(() => {
    setSelectedNode(null)
    setHighlightedEdges([])
  }, [])
  
  // Search functionality
  const handleSearch = useCallback((query: string) => {
    setSearchQuery(query)
    
    if (!query.trim()) {
      setSelectedNode(null)
      setHighlightedEdges([])
      return
    }
    
    // Find matching table
    const matchingNode = diagramData.nodes.find((node) =>
      node.data.label.toLowerCase().includes(query.toLowerCase())
    )
    
    if (matchingNode) {
      setSelectedNode(matchingNode.id)
      
      // Highlight connected edges
      const connectedEdges = diagramData.edges
        .filter((edge) => edge.source === matchingNode.id || edge.target === matchingNode.id)
        .map((edge) => edge.id)
      
      setHighlightedEdges(connectedEdges)
      
      // Focus on the node
      setTimeout(() => {
        fitView({ nodes: [matchingNode], duration: 800, padding: 0.3 })
      }, 100)
    }
  }, [diagramData.nodes, diagramData.edges, fitView])
  

  // Handle edge hover
  const handleEdgeMouseEnter = useCallback((_event: React.MouseEvent, edge: Edge) => {
    setHoveredEdge(edge)
  }, [])
  
  const handleEdgeMouseLeave = useCallback(() => {
    setHoveredEdge(null)
  }, [])

  return (
    <Card className="w-full h-[1000px] p-4 bg-gradient-to-br from-gray-50 to-white dark:from-gray-900 dark:to-gray-800 border-2 border-gray-200 dark:border-gray-700">
      {/* Instructions Banner */}
      <div className="mb-2 bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-700 rounded-lg p-2">
        <p className="text-xs text-blue-700 dark:text-blue-300 flex items-center gap-2">
          <Link2 className="w-3 h-3" />
          <span>Lines connect from <strong>PK column</strong> (yellow dot →) to <strong>FK column</strong> (blue dot). Parallel edges use dashed/step lines for clarity. Hover over lines for details.</span>
        </p>
      </div>
      
      {/* Connection Info Panel - Shows on hover */}
      {hoveredEdge && (
        <div className="absolute top-32 right-8 z-50 bg-white dark:bg-gray-800 border-2 border-blue-500 rounded-lg shadow-2xl p-4 min-w-[300px]">
          <div className="space-y-2">
            <div className="flex items-center gap-2 border-b border-gray-200 dark:border-gray-700 pb-2">
              <Link2 className="w-4 h-4 text-blue-500" />
              <span className="font-semibold text-gray-900 dark:text-white">Connection Details</span>
            </div>
            <div className="space-y-1.5 text-sm">
              <div>
                <span className="text-gray-500 dark:text-gray-400">Primary Key Table:</span>
                <div className="font-mono font-bold text-yellow-600 dark:text-yellow-400 ml-2">
                  {hoveredEdge.data?.pkTable || hoveredEdge.source}
                </div>
              </div>
              <div>
                <span className="text-gray-500 dark:text-gray-400">Primary Key Column:</span>
                <div className="font-mono font-bold text-yellow-600 dark:text-yellow-400 ml-2 flex items-center gap-1">
                  <span className="w-2 h-2 bg-yellow-500 rounded-full"></span>
                  {hoveredEdge.data?.pkColumn || hoveredEdge.data?.fromColumn}
                </div>
              </div>
              <div className="text-center text-gray-400">↓</div>
              <div>
                <span className="text-gray-500 dark:text-gray-400">Foreign Key Table:</span>
                <div className="font-mono font-bold text-blue-600 dark:text-blue-400 ml-2">
                  {hoveredEdge.data?.fkTable || hoveredEdge.target}
                </div>
              </div>
              <div>
                <span className="text-gray-500 dark:text-gray-400">Foreign Key Column:</span>
                <div className="font-mono font-bold text-blue-600 dark:text-blue-400 ml-2 flex items-center gap-1">
                  <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                  {hoveredEdge.data?.fkColumn || hoveredEdge.data?.toColumn}
                </div>
              </div>
              <div className="mt-3 pt-2 border-t border-gray-200 dark:border-gray-700">
                <span className="text-gray-500 dark:text-gray-400 text-xs">Relationship Type:</span>
                <div className="font-semibold text-purple-600 dark:text-purple-400 uppercase text-xs mt-1">
                  {hoveredEdge.data?.relationshipType?.replace('_', '-') || 'many-to-one'}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
      
      {/* Search Bar */}
      <div className="mb-3 flex items-center gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
          <Input
            type="text"
            placeholder="Search tables..."
            value={searchQuery}
            onChange={(e) => handleSearch(e.target.value)}
            className="pl-10 pr-10 bg-white dark:bg-gray-800"
          />
          {searchQuery && (
            <button
              onClick={() => {
                setSearchQuery('')
                setSelectedNode(null)
                setHighlightedEdges([])
              }}
              className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
        
        {selectedNode && (
          <div className="text-xs text-gray-600 dark:text-gray-400 bg-blue-50 dark:bg-blue-900/20 px-3 py-1.5 rounded-lg">
            Showing relationships for: <strong>{selectedNode}</strong>
          </div>
        )}
      </div>
      
      <div className="h-[calc(100%-190px)] rounded-lg overflow-hidden border-2 border-gray-200 dark:border-gray-700">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
          onEdgeMouseEnter={handleEdgeMouseEnter}
          onEdgeMouseLeave={handleEdgeMouseLeave}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ 
            padding: 0.15,
            includeHiddenNodes: false,
            minZoom: 0.3,
            maxZoom: 1.5
          }}
          minZoom={0.2}
          maxZoom={1.8}
          defaultViewport={{ x: 0, y: 0, zoom: 0.6 }}
          defaultEdgeOptions={{
            type: 'smoothstep',
            animated: false,
          }}
          nodesDraggable={true}
          nodesConnectable={false}
          elementsSelectable={true}
          snapToGrid={true}
          snapGrid={[15, 15]}
        >
          <Controls 
            className="bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg shadow-lg" 
            showInteractive={false}
          />
          <Background 
            variant={BackgroundVariant.Dots} 
            gap={16} 
            size={1}
            className="bg-gray-50 dark:bg-gray-900"
          />
          <MiniMap
            className="bg-white dark:bg-gray-800 border-2 border-gray-300 dark:border-gray-600 rounded-lg shadow-lg"
            nodeStrokeWidth={3}
            nodeColor={(node) => {
              if (node.data?.isPrimaryTable) return '#3b82f6' // blue
              return '#8b5cf6' // purple
            }}
            maskColor="rgba(0, 0, 0, 0.1)"
            position="top-right"
            style={{
              width: 150,
              height: 100,
            }}
            zoomable
            pannable
          />
        </ReactFlow>
      </div>
      
      {/* Legend */}
      <div className="mt-4 flex items-center gap-4 flex-wrap p-3 bg-gray-50 dark:bg-gray-800/50 rounded-lg border border-gray-200 dark:border-gray-700">
        <div className="text-xs font-semibold text-gray-700 dark:text-gray-300">
          Legend:
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-green-500"></div>
          <span className="text-xs text-gray-600 dark:text-gray-400">Many-to-One</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-blue-500"></div>
          <span className="text-xs text-gray-600 dark:text-gray-400">One-to-Many</span>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-purple-500"></div>
          <span className="text-xs text-gray-600 dark:text-gray-400">Many-to-Many</span>
        </div>
        <div className="flex items-center gap-2 ml-auto">
          <Key className="w-3 h-3 text-yellow-600" />
          <span className="text-xs text-gray-600 dark:text-gray-400">Primary Key</span>
        </div>
        <div className="flex items-center gap-2">
          <Link2 className="w-3 h-3 text-blue-600" />
          <span className="text-xs text-gray-600 dark:text-gray-400">Foreign Key</span>
        </div>
      </div>
    </Card>
  )
}

// Wrapper component with ReactFlowProvider
export function RelationshipDiagram(props: RelationshipDiagramProps) {
  return (
    <ReactFlowProvider>
      <DiagramContent {...props} />
    </ReactFlowProvider>
  )
}


