"use client"

import type React from "react"
import { useState, useEffect, useRef } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Plus, MapPin } from "lucide-react"

interface AddressFormProps {
  onAddAddress: (address: string) => void
  placeholder?: string
  initialValue?: string
}

interface Suggestion {
  address: string
  description: string
}

export function AddressForm({ onAddAddress, placeholder = "Введите адрес" }: AddressFormProps) {
  const [newAddress, setNewAddress] = useState("")
  const [suggestions, setSuggestions] = useState<Suggestion[]>([])
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [selectedIndex, setSelectedIndex] = useState(-1)
  const [ymapsReady, setYmapsReady] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const suggestionsRef = useRef<HTMLDivElement>(null)
  const debounceTimerRef = useRef<NodeJS.Timeout | undefined>(undefined)

  // Check if Yandex Maps API is ready
  useEffect(() => {
    const checkYmapsReady = () => {
      if (typeof window !== "undefined" && (window as any).ymaps) {
        const ymaps = (window as any).ymaps
        ymaps.ready(() => {
          console.log("[v0] Yandex Maps API is ready for suggestions")
          setYmapsReady(true)
        })
      } else {
        setTimeout(checkYmapsReady, 500)
      }
    }
    checkYmapsReady()
  }, [])

  const fetchSuggestions = async (query: string) => {
    if (!ymapsReady || !query.trim() || query.length < 3) {
      setSuggestions([])
      return
    }

    try {
      const ymaps = (window as any).ymaps

      if (!ymaps || !ymaps.geocode) {
        console.log("[v0] Yandex Maps API not ready yet")
        return
      }

      console.log("[v0] Searching for:", query)

      // Use geocode to search for addresses
      const result = await ymaps.geocode(query, {
        results: 7,
        boundedBy: [
          [46.8, 39.2], // Southwest corner of Rostov region
          [47.6, 40.2], // Northeast corner of Rostov region
        ],
      })

      const geoObjects = result.geoObjects
      const newSuggestions: Suggestion[] = []

      for (let i = 0; i < geoObjects.getLength(); i++) {
        const geoObject = geoObjects.get(i)
        const address = geoObject.getAddressLine()
        const description = geoObject.properties.get("description") || ""

        newSuggestions.push({
          address,
          description,
        })
      }

      console.log("[v0] Found suggestions:", newSuggestions.length)
      setSuggestions(newSuggestions)
      setShowSuggestions(newSuggestions.length > 0)
      setSelectedIndex(-1)
    } catch (error) {
      console.error("[v0] Error fetching suggestions:", error)
      console.error("[v0] Error details:", JSON.stringify(error, null, 2))
      setSuggestions([])
      setShowSuggestions(false)
    }
  }

  // Debounced search
  useEffect(() => {
    if (debounceTimerRef.current) {
      clearTimeout(debounceTimerRef.current)
    }

    debounceTimerRef.current = setTimeout(() => {
      fetchSuggestions(newAddress)
    }, 300)

    return () => {
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current)
      }
    }
  }, [newAddress, ymapsReady])

  // Handle click outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        suggestionsRef.current &&
        !suggestionsRef.current.contains(event.target as Node) &&
        inputRef.current &&
        !inputRef.current.contains(event.target as Node)
      ) {
        setShowSuggestions(false)
      }
    }

    document.addEventListener("mousedown", handleClickOutside)
    return () => document.removeEventListener("mousedown", handleClickOutside)
  }, [])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (!showSuggestions || suggestions.length === 0) return

    switch (e.key) {
      case "ArrowDown":
        e.preventDefault()
        setSelectedIndex((prev) => (prev < suggestions.length - 1 ? prev + 1 : prev))
        break
      case "ArrowUp":
        e.preventDefault()
        setSelectedIndex((prev) => (prev > 0 ? prev - 1 : -1))
        break
      case "Enter":
        e.preventDefault()
        if (selectedIndex >= 0 && selectedIndex < suggestions.length) {
          selectSuggestion(suggestions[selectedIndex])
        } else if (newAddress.trim()) {
          handleSubmit(e as any)
        }
        break
      case "Escape":
        setShowSuggestions(false)
        setSelectedIndex(-1)
        break
    }
  }

  const selectSuggestion = (suggestion: Suggestion) => {
    setNewAddress(suggestion.address)
    setShowSuggestions(false)
    setSuggestions([])
    setSelectedIndex(-1)
    inputRef.current?.focus()
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (newAddress.trim()) {
      onAddAddress(newAddress.trim())
      setNewAddress("")
      setSuggestions([])
      setShowSuggestions(false)
    }
  }

  return (
    <div className="relative">
      <form onSubmit={handleSubmit} className="flex gap-2">
        <div className="relative flex-1">
          <Input
            ref={inputRef}
            placeholder={placeholder}
            value={newAddress}
            onChange={(e) => setNewAddress(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => suggestions.length > 0 && setShowSuggestions(true)}
            className="flex-1"
            autoComplete="off"
          />

          {showSuggestions && suggestions.length > 0 && (
            <div
              ref={suggestionsRef}
              className="absolute top-full left-0 right-0 z-50 mt-1 max-h-[300px] overflow-y-auto rounded-md border border-border bg-popover shadow-lg"
            >
              {suggestions.map((suggestion, index) => (
                <button
                  key={index}
                  type="button"
                  onClick={() => selectSuggestion(suggestion)}
                  className={`flex w-full items-start gap-2 px-3 py-2 text-left text-sm transition-colors hover:bg-accent ${
                    index === selectedIndex ? "bg-accent" : ""
                  }`}
                >
                  <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
                  <div className="flex-1 min-w-0">
                    <div className="font-medium text-foreground">{suggestion.address}</div>
                    {suggestion.description && (
                      <div className="text-xs text-muted-foreground truncate">{suggestion.description}</div>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
        <Button type="submit" size="icon" className="shrink-0">
          <Plus className="h-4 w-4" />
        </Button>
      </form>
    </div>
  )
}
