"use client"

import { useState, useCallback } from "react"
import { Card } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Navigation, Loader2, Download } from "lucide-react"
import { AddressForm } from "@/components/address-form"
import { AddressList } from "@/components/address-list"
import { OptimizedRouteDisplay } from "@/components/optimized-route-display"
import { YandexMap } from "@/components/yandex-map"

interface Address {
  id: string
  address: string
  coordinates?: [number, number]
}

interface OptimizationResult {
  optimized_addresses: string[]
  total_distance?: number
  total_time?: number
  savings?: {
    distance: number
    time: number
  }
}

export function RouteOptimizer() {
  const [addresses, setAddresses] = useState<Address[]>([])
  const [isOptimizing, setIsOptimizing] = useState(false)
  const [optimizedRoute, setOptimizedRoute] = useState<Address[]>([])
  const [routeStats, setRouteStats] = useState<{
    totalDistance?: number
    totalTime?: number
    savings?: { distance: number; time: number }
  }>({})

  const addAddress = (address: string) => {
    const newAddr: Address = {
      id: Date.now().toString(),
      address: address,
    }
    setAddresses([...addresses, newAddr])
    // Clear optimized route when addresses change
    setOptimizedRoute([])
    setRouteStats({})
  }

  const removeAddress = (id: string) => {
    setAddresses(addresses.filter((addr) => addr.id !== id))
    setOptimizedRoute([])
    setRouteStats({})
  }

  const handleAddressesGeocoded = useCallback((geocodedAddresses: Address[]) => {
    setAddresses((prev) => {
      return prev.map((addr) => {
        const geocoded = geocodedAddresses.find((g) => g.id === addr.id)
        return geocoded || addr
      })
    })
  }, [])

  const optimizeRoute = async () => {
    if (addresses.length < 2) {
      alert("Добавьте минимум 2 адреса для оптимизации маршрута")
      return
    }

    setIsOptimizing(true)

    try {
      const response = await fetch("http://localhost:8000/optimize", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          addresses: addresses.map((addr) => addr.address),
        }),
      })

      if (!response.ok) {
        throw new Error("Ошибка оптимизации маршрута")
      }

      const data: OptimizationResult = await response.json()

      const optimized = data.optimized_addresses || []
      const optimizedAddresses = optimized.map((addr: string, index: number) => {
        const found = addresses.find((a) => a.address === addr)
        return found || { id: `opt-${index}`, address: addr }
      })

      setOptimizedRoute(optimizedAddresses)
      setRouteStats({
        totalDistance: data.total_distance,
        totalTime: data.total_time,
        savings: data.savings,
      })
    } catch (error) {
      console.error("Error optimizing route:", error)
      alert("Не удалось оптимизировать маршрут. Проверьте подключение к серверу.")
    } finally {
      setIsOptimizing(false)
    }
  }

  const exportRoute = () => {
    const routeData = {
      addresses: addresses.map((a) => a.address),
      optimizedRoute: optimizedRoute.map((a) => a.address),
      stats: routeStats,
      exportedAt: new Date().toISOString(),
    }
    const blob = new Blob([JSON.stringify(routeData, null, 2)], { type: "application/json" })
    const url = URL.createObjectURL(blob)
    const a = document.createElement("a")
    a.href = url
    a.download = `route-${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-secondary/20 to-background">
      {/* Header */}
      <header className="border-b border-border/50 bg-background/80 backdrop-blur-sm">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary">
                <Navigation className="h-6 w-6 text-primary-foreground" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-foreground">Центр-Инвест</h1>
                <p className="text-sm text-muted-foreground">Оптимизация маршрутов</p>
              </div>
            </div>
            {optimizedRoute.length > 0 && (
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={exportRoute}>
                  <Download className="mr-2 h-4 w-4" />
                  Экспорт
                </Button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-4 py-12">
        <div className="mx-auto max-w-4xl text-center">
          <h2 className="text-balance text-4xl font-bold tracking-tight text-foreground sm:text-5xl">
            Интеллектуальное управление временем
          </h2>
          <p className="mt-4 text-pretty text-lg leading-relaxed text-muted-foreground">
            Предприниматель каждый день находится в постоянном движении: встречи с клиентами, решение задач в разных
            концах города, поездки для оформления документов. Оптимизируйте свои маршруты и экономьте самый ценный
            ресурс — время.
          </p>
        </div>
      </section>

      {/* Main Content */}
      <section className="container mx-auto px-4 pb-12">
        <div className="mx-auto grid max-w-7xl gap-6 lg:grid-cols-2">
          {/* Address Management Panel */}
          <Card className="p-6 shadow-lg">
            <div className="mb-6">
              <h3 className="text-xl font-semibold text-foreground">Управление адресами</h3>
              <p className="mt-1 text-sm text-muted-foreground">Добавьте адреса для построения оптимального маршрута</p>
            </div>

            <div className="mb-6">
              <AddressForm onAddAddress={addAddress} />
            </div>

            <div className="mb-6">
              <AddressList addresses={addresses} onRemoveAddress={removeAddress} />
            </div>

            <Button
              onClick={optimizeRoute}
              disabled={addresses.length < 2 || isOptimizing}
              className="w-full"
              size="lg"
            >
              {isOptimizing ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Оптимизация...
                </>
              ) : (
                <>
                  <Navigation className="mr-2 h-4 w-4" />
                  Оптимизировать маршрут
                </>
              )}
            </Button>
          </Card>

          {/* Map and Optimized Route Panel */}
          <Card className="p-6 shadow-lg">
            <div className="mb-6">
              <h3 className="text-xl font-semibold text-foreground">Карта маршрута</h3>
              <p className="mt-1 text-sm text-muted-foreground">Визуализация оптимального маршрута</p>
            </div>

            <div className="mb-6 aspect-square w-full overflow-hidden rounded-lg">
              <YandexMap
                addresses={addresses}
                optimizedRoute={optimizedRoute}
                onAddressesGeocoded={handleAddressesGeocoded}
              />
            </div>

            <OptimizedRouteDisplay
              route={optimizedRoute}
              totalDistance={routeStats.totalDistance}
              totalTime={routeStats.totalTime}
              savings={routeStats.savings}
            />
          </Card>
        </div>
      </section>
    </div>
  )
}
