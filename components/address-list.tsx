"use client"

import { Button } from "@/components/ui/button"
import { MapPin, X } from "lucide-react"

interface Address {
  id: string
  address: string
  coordinates?: [number, number]
}

interface AddressListProps {
  addresses: Address[]
  onRemoveAddress: (id: string) => void
  onReorderAddresses?: (addresses: Address[]) => void
}

export function AddressList({ addresses, onRemoveAddress }: AddressListProps) {
  if (addresses.length === 0) {
    return (
      <div className="rounded-lg border-2 border-dashed border-border p-8 text-center">
        <MapPin className="mx-auto h-12 w-12 text-muted-foreground/50" />
        <p className="mt-2 text-sm text-muted-foreground">Адреса не добавлены</p>
        <p className="mt-1 text-xs text-muted-foreground">Добавьте минимум 2 адреса для оптимизации</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {addresses.map((addr, index) => (
        <div
          key={addr.id}
          className="group flex items-center gap-3 rounded-lg border border-border bg-card p-3 transition-all hover:bg-accent hover:shadow-sm"
        >
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary/10 text-sm font-semibold text-primary">
            {index + 1}
          </div>
          <div className="flex-1 truncate text-sm text-card-foreground">{addr.address}</div>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => onRemoveAddress(addr.id)}
            className="h-8 w-8 shrink-0 opacity-0 transition-opacity group-hover:opacity-100"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
      ))}
    </div>
  )
}
