"use client"

import { useState } from "react"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Network, Table, Info, GitBranch, FileText } from "lucide-react"
import type { RelationshipExplanationResponse } from "@/types"
import { RelationshipDiagram } from "@/components/relationship-diagram"

interface RelationshipExplanationDisplayProps {
  data: RelationshipExplanationResponse
}

export function RelationshipExplanationDisplay({ data }: RelationshipExplanationDisplayProps) {
  const { relationship_info, database_type, processing_time_ms } = data
  const [viewMode, setViewMode] = useState<'text' | 'diagram'>('text')

  // Safety check: if relationship_info has an error, show error message
  if (!relationship_info) {
    return (
      <Card className="p-6 bg-red-50 dark:bg-red-950/20 border-red-200 dark:border-red-800">
        <div className="flex items-start gap-4">
          <div className="p-3 bg-red-500 dark:bg-red-600 rounded-lg">
            <Info className="w-6 h-6 text-white" />
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
              ❌ Relationship Analysis Error
            </h2>
            <p className="text-sm text-red-600 dark:text-red-400">
              Failed to analyze relationships
            </p>
          </div>
        </div>
      </Card>
    )
  }

  if (relationship_info.type === "error") {
    return (
      <Card className="p-6 bg-red-50 dark:bg-red-950/20 border-red-200 dark:border-red-800">
        <div className="flex items-start gap-4">
          <div className="p-3 bg-red-500 dark:bg-red-600 rounded-lg">
            <Info className="w-6 h-6 text-white" />
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-2">
              ❌ Relationship Analysis Error
            </h2>
            <p className="text-sm text-red-600 dark:text-red-400">
              {relationship_info.error || "Failed to analyze relationships"}
            </p>
          </div>
        </div>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header Card with View Toggle */}
      <Card className="p-6 bg-gradient-to-br from-blue-50 to-purple-50 dark:from-blue-950/20 dark:to-purple-950/20 border-blue-200 dark:border-blue-800">
        <div className="flex items-start gap-4">
          <div className="p-3 bg-blue-500 dark:bg-blue-600 rounded-lg">
            <Network className="w-6 h-6 text-white" />
          </div>
          <div className="flex-1">
            <div className="flex items-center justify-between mb-2">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white">
              🔗 Relationship Explanation
            </h2>
              
              {/* View Toggle Buttons */}
              {relationship_info.diagram_data && (
                <div className="flex gap-2">
                  <Button
                    variant={viewMode === 'text' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setViewMode('text')}
                    className="flex items-center gap-2"
                  >
                    <FileText className="w-4 h-4" />
                    Text View
                  </Button>
                  <Button
                    variant={viewMode === 'diagram' ? 'default' : 'outline'}
                    size="sm"
                    onClick={() => setViewMode('diagram')}
                    className="flex items-center gap-2"
                  >
                    <GitBranch className="w-4 h-4" />
                    Diagram View
                  </Button>
                </div>
              )}
            </div>
            
            <p className="text-sm text-gray-600 dark:text-gray-400 mb-3">
              {relationship_info.summary || "Database relationship analysis"}
            </p>
            <div className="flex items-center gap-3 flex-wrap">
              <Badge variant="outline" className="bg-white dark:bg-gray-800">
                <Table className="w-3 h-3 mr-1" />
                {database_type?.toUpperCase() || "DATABASE"}
              </Badge>
              <Badge variant="outline" className="bg-white dark:bg-gray-800">
                <Info className="w-3 h-3 mr-1" />
                {relationship_info.tables_involved?.length || 0} table(s)
              </Badge>
              <Badge variant="outline" className="bg-white dark:bg-gray-800">
                ⏱️ {processing_time_ms || 0}ms
              </Badge>
            </div>
          </div>
        </div>
      </Card>

      {/* Diagram View */}
      {viewMode === 'diagram' && relationship_info.diagram_data && (
        <RelationshipDiagram diagramData={relationship_info.diagram_data} />
      )}

      {/* Text View - Explanation Content */}
      {viewMode === 'text' && relationship_info.explanation && (
      <Card className="p-6 bg-white dark:bg-gray-900">
        <div className="space-y-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white flex items-center gap-2">
            <Info className="w-5 h-5 text-blue-500" />
            Detailed Explanation
          </h3>
          
          <div className="bg-gray-50 dark:bg-gray-800/50 rounded-lg p-4 border border-gray-200 dark:border-gray-700">
            <div className="text-sm text-gray-800 dark:text-gray-200 whitespace-pre-wrap font-sans leading-relaxed">
              {relationship_info.explanation.split('\n').map((line, index) => {
                // Handle markdown headers (## and ###)
                if (line.startsWith('### ')) {
                  return (
                    <h3 key={index} className="text-base font-bold mt-4 mb-2 text-gray-900 dark:text-white">
                      {line.replace('### ', '')}
                    </h3>
                  )
                }
                if (line.startsWith('## ')) {
                  return (
                    <h2 key={index} className="text-lg font-bold mt-5 mb-3 text-gray-900 dark:text-white border-b border-gray-300 dark:border-gray-600 pb-2">
                      {line.replace('## ', '')}
                    </h2>
                  )
                }
                if (line.startsWith('# ')) {
                  return (
                    <h1 key={index} className="text-xl font-bold mt-5 mb-3 text-gray-900 dark:text-white border-b-2 border-gray-400 dark:border-gray-500 pb-2">
                      {line.replace('# ', '')}
                    </h1>
                  )
                }
                
                // Handle numbered list items (no color highlighting, just regular text)
                if (/^\d+\.\s/.test(line)) {
                  return (
                    <div key={index} className="mb-2 ml-4">
                      {line}
                    </div>
                  )
                }
                
                // Handle relationship lines (no color highlighting)
                if (line.includes(' → ') && line.includes('(') && line.includes(')')) {
                  return (
                    <div key={index} className="mb-2 ml-2">
                      {line}
                    </div>
                  )
                }
                
                // Handle special sections (💡 Example:, ⚡ Enables:, 📊 Database Overview, 🔗 Key Relationships, 🔍 Query Strategy, etc.)
                if (line.match(/^(💡|⚡|📊|🔗|🔍)\s*(Example|Enables|Database Overview|Key Relationships|Query Strategy):/)) {
                  return (
                    <h4 key={index} className="text-base font-bold mt-4 mb-2 text-gray-900 dark:text-white">
                      {line}
                    </h4>
                  )
                }
                
                // Handle lines starting with emoji and text (like "📊 Database: 11 tables, 12 relationships")
                if (line.match(/^(📊|🔗|💡|⚡|🔍)\s/)) {
                  return (
                    <p key={index} className="mb-2 font-semibold text-gray-900 dark:text-white">
                      {line}
                    </p>
                  )
                }
                
                // Handle bold text (**text**)
                if (line.includes('**')) {
                  const parts = line.split(/(\*\*.*?\*\*)/g)
                  return (
                    <p key={index} className="mb-2">
                      {parts.map((part, partIndex) => {
                        if (part.startsWith('**') && part.endsWith('**')) {
                          return <strong key={partIndex} className="font-bold text-gray-900 dark:text-white">{part.slice(2, -2)}</strong>
                        }
                        return <span key={partIndex}>{part}</span>
                      })}
                    </p>
                  )
                }
                
                // Handle italic text (*text*)
                if (line.includes('*') && !line.includes('**')) {
                  const parts = line.split(/(\*.*?\*)/g)
                  return (
                    <p key={index} className="mb-2">
                      {parts.map((part, partIndex) => {
                        if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
                          return <em key={partIndex} className="italic text-gray-700 dark:text-gray-300">{part.slice(1, -1)}</em>
                        }
                        return <span key={partIndex}>{part}</span>
                      })}
                    </p>
                  )
                }
                
                // Regular line - no color highlighting, just plain text
                if (line.trim() === '') {
                  return <br key={index} />
                }
                
                // Handle bullet points with dashes
                if (line.trim().startsWith('- ')) {
                  return (
                    <p key={index} className="mb-2 ml-2">
                      <span className="text-gray-600 dark:text-gray-400 mr-2">•</span>
                      {line.replace(/^-\s*/, '')}
                    </p>
                  )
                }
                
                return (
                  <p key={index} className="mb-2">
                    {line}
                  </p>
                )
              })}
            </div>
          </div>
        </div>
      </Card>
      )}

      {/* Text View - Tables Involved */}
      {viewMode === 'text' && relationship_info.tables_involved && relationship_info.tables_involved.length > 0 && (
      <Card className="p-6 bg-white dark:bg-gray-900">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Table className="w-5 h-5 text-green-500" />
          Tables Involved
        </h3>
        
        <div className="flex items-center gap-2 flex-wrap">
          {relationship_info.tables_involved.map((table, index) => (
            <Badge
              key={index}
              variant="outline"
              className="px-3 py-1.5 bg-gradient-to-r from-green-50 to-blue-50 dark:from-green-950/20 dark:to-blue-950/20 border-green-300 dark:border-green-700"
            >
              <Table className="w-3 h-3 mr-1.5" />
              <span className="font-mono text-sm">{table}</span>
            </Badge>
          ))}
        </div>
      </Card>
      )}

      {/* Text View - Info Box */}
      {viewMode === 'text' && (
      <Card className="p-4 bg-blue-50 dark:bg-blue-950/20 border-blue-200 dark:border-blue-800">
        <div className="flex items-start gap-2">
          <Info className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-blue-700 dark:text-blue-300">
            <p className="font-medium mb-1">💡 Understanding Relationships</p>
            <p>
              This explanation shows how tables are connected through foreign keys. 
              These relationships enable complex queries across multiple tables using JOINs.
            </p>
          </div>
        </div>
      </Card>
      )}
    </div>
  )
}

