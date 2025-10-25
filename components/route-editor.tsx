"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { ArrowUp, ArrowDown, GripVertical, RotateCcw } from "lucide-react"

interface Address {
  id: string
  address: string
  coordinates?: [number, number]
}

interface RouteEditorProps {
  route: Address[]
  onRouteChange: (newRoute: Address[]) => void
  onReset: () => void
}

export function RouteEditor({ route, onRouteChange, onReset }: RouteEditorProps) {
  const [draggedIndex, setDraggedIndex] = useState<number | null>(null)

  const moveAddress = (fromIndex: number, toIndex: number) => {
    if (toIndex < 0 || toIndex >= route.length) return
    
    const newRoute = [...route]
    const [movedItem] = newRoute.splice(fromIndex, 1)
    newRoute.splice(toIndex, 0, movedItem)
    onRouteChange(newRoute)
  }

  const moveUp = (index: number) => {
    if (index > 0) {
      moveAddress(index, index - 1)
    }
  }

  const moveDown = (index: number) => {
    if (index < route.length - 1) {
      moveAddress(index, index + 1)
    }
  }

  if (route.length === 0) {
    return null
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-semibold text-foreground">Редактирование маршрута</h4>
        <Button
          variant="outline"
          size="sm"
          onClick={onReset}
          className="text-xs"
        >
          <RotateCcw className="mr-1 h-3 w-3" />
          Сбросить
        </Button>
      </div>
      
      <div className="space-y-2">
        {route.map((addr, index) => (
          <Card
            key={addr.id}
            className={`p-3 transition-all ${
              draggedIndex === index ? "bg-primary/10 border-primary" : "bg-card"
            }`}
          >
            <div className="flex items-center gap-3">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                {index + 1}
              </div>
              
              <div className="flex-1 min-w-0">
                <div className="truncate text-sm font-medium text-card-foreground">
                  {addr.address}
                </div>
              </div>
              
              <div className="flex items-center gap-1">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => moveUp(index)}
                  disabled={index === 0}
                  className="h-8 w-8 p-0"
                >
                  <ArrowUp className="h-3 w-3" />
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => moveDown(index)}
                  disabled={index === route.length - 1}
                  className="h-8 w-8 p-0"
                >
                  <ArrowDown className="h-3 w-3" />
                </Button>
                <div className="cursor-grab active:cursor-grabbing">
                  <GripVertical className="h-4 w-4 text-muted-foreground" />
                </div>
              </div>
            </div>
          </Card>
        ))}
      </div>
      
      <div className="text-xs text-muted-foreground">
        💡 Используйте стрелки для изменения порядка или перетаскивайте элементы
      </div>
    </div>
  )
}