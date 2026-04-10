"use client"

import React from 'react'
import { Handle, Position } from 'reactflow'
import { Table, Key, Link2 } from 'lucide-react'

interface TableNodeData {
  label: string
  columns: string[]
  isPrimaryTable: boolean
  connectionCount?: number
  pkConnectedColumns?: string[]
  fkConnectedColumns?: string[]
}

interface TableNodeProps {
  data: TableNodeData
  selected?: boolean
}

export function TableNode({ data, selected }: TableNodeProps) {
  const {
    label,
    columns,
    isPrimaryTable,
    pkConnectedColumns = [],
    fkConnectedColumns = [],
  } = data

  // Determine styling based on node type
  const headerBgClass = isPrimaryTable
    ? 'bg-gradient-to-r from-blue-600 to-blue-700'
    : 'bg-gradient-to-r from-purple-500 to-indigo-600'
    
  const borderClass = selected
    ? 'border-4 border-yellow-400 shadow-2xl'
    : 'border-2 border-gray-300 dark:border-gray-600 shadow-lg hover:shadow-xl'

  return (
    <div className={`bg-white dark:bg-gray-800 rounded-lg ${borderClass} transition-all duration-200 w-[300px]`}>
      
      {/* Table Header */}
      <div className={`p-3 ${headerBgClass} text-white rounded-t-lg`}>
        <div className="flex items-center gap-2 justify-between">
          <div className="flex items-center gap-2">
            <Table className="w-5 h-5" />
            <span className="font-bold text-sm uppercase tracking-wide">
              {label}
            </span>
          </div>
          {isPrimaryTable && (
            <span className="text-xs bg-white/20 px-2 py-0.5 rounded-full">
              Primary
            </span>
          )}
        </div>
      </div>
      
      {/* Table Columns */}
      <div className="p-3 bg-gradient-to-b from-white to-gray-50 dark:from-gray-800 dark:to-gray-850 rounded-b-lg">
        <div className="space-y-0.5 max-h-[200px] overflow-y-auto scrollbar-thin scrollbar-thumb-gray-400 scrollbar-track-gray-200">
          {columns && columns.length > 0 ? (
            // Sort columns: PK first, then FK, then regular columns
            [...columns].sort((a, b) => {
              const aIsPK = a.includes('🔑')
              const bIsPK = b.includes('🔑')
              const aIsFK = a.includes('🔗')
              const bIsFK = b.includes('🔗')
              
              // PK columns first
              if (aIsPK && !bIsPK) return -1
              if (!aIsPK && bIsPK) return 1
              
              // FK columns second
              if (aIsFK && !bIsFK && !aIsPK) return -1
              if (!aIsFK && bIsFK && !bIsPK) return 1
              
              // Regular columns last
              return 0
            }).map((col: string, index: number) => {
              const isPK = col.includes('🔑')
              const isFK = col.includes('🔗')
              const colName = col.replace('🔑', '').replace('🔗', '').trim()
              const isPkConnected = pkConnectedColumns.includes(colName)
              const isFkConnected = fkConnectedColumns.includes(colName)
              
              return (
                <div
                  key={index}
                  className={`
                    text-xs font-mono py-1.5 px-2 rounded flex items-center gap-2 relative
                    ${isPK ? 'bg-yellow-50 dark:bg-yellow-900/20 text-yellow-800 dark:text-yellow-300 font-semibold border-l-4 border-yellow-500' :
                      isFK ? 'bg-blue-50 dark:bg-blue-900/20 text-blue-800 dark:text-blue-300 font-medium border-l-4 border-blue-500' :
                      'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700'}
                  `}
                  title={isPK ? `Primary Key: ${colName}` : isFK ? `Foreign Key: ${colName}` : colName}
                >
                  {/* Connection Handle for PK - RIGHT side (starts connections FROM PK table) */}
                  {isPK && (
                    <>
                      <Key className="w-3 h-3 text-yellow-600 dark:text-yellow-400" />
                      {isPkConnected && (
                        <>
                      <Handle
                        type="source"
                        position={Position.Right}
                            id={`pk-${colName}`}
                            className="!w-4 !h-4 !bg-yellow-500 !border-2 !border-white !shadow-lg"
                        style={{ 
                          right: '-8px',
                          top: '50%',
                              transform: 'translateY(-50%)',
                            }}
                          />
                          <span
                            className="absolute rounded-full bg-yellow-500 border-2 border-white shadow-md"
                            style={{
                              right: '-14px',
                              top: '50%',
                              width: '10px',
                              height: '10px',
                              transform: 'translateY(-50%)',
                        }}
                      />
                        </>
                      )}
                    </>
                  )}
                  
                  {/* Connection Handle for FK - LEFT side (receives connections TO FK table) */}
                  {isFK && (
                    <>
                      {isFkConnected && (
                    <>
                      <Handle
                        type="target"
                        position={Position.Left}
                            id={`fk-${colName}`}
                            className="!w-4 !h-4 !bg-blue-500 !border-2 !border-white !shadow-lg"
                        style={{ 
                          left: '-8px',
                          top: '50%',
                              transform: 'translateY(-50%)',
                        }}
                      />
                          <span
                            className="absolute rounded-full bg-blue-500 border-2 border-white shadow-md"
                            style={{
                              left: '-14px',
                              top: '50%',
                              width: '10px',
                              height: '10px',
                              transform: 'translateY(-50%)',
                            }}
                          />
                        </>
                      )}
                      <Link2 className="w-3 h-3 text-blue-600 dark:text-blue-400" />
                    </>
                  )}
                  
                  <span className="truncate flex-1">{colName}</span>
                  {isPK && isPkConnected && (
                    <span className="text-yellow-400 text-xs font-bold">→</span>
                  )}
                </div>
              )
            })
          ) : (
            <div className="text-xs text-gray-400 italic py-2 text-center">
              No columns available
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// Export as default for React Flow nodeTypes
export default TableNode

