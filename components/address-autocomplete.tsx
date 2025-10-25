'use client'

import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { MapPin, Search } from 'lucide-react'
import { useState, useEffect, useRef } from 'react'

interface AddressSuggestion {
	address: string
	coordinates?: [number, number]
}

interface AddressAutocompleteProps {
	value: string
	onChange: (value: string) => void
	onSelect: (address: string, coordinates?: [number, number]) => void
	placeholder?: string
	label?: string
	error?: string
	className?: string
}

export function AddressAutocomplete({
	value,
	onChange,
	onSelect,
	placeholder = "Введите адрес",
	label,
	error,
	className
}: AddressAutocompleteProps) {
	const [suggestions, setSuggestions] = useState<AddressSuggestion[]>([])
	const [isOpen, setIsOpen] = useState(false)
	const [isLoading, setIsLoading] = useState(false)
	const inputRef = useRef<HTMLInputElement>(null)
	const suggestionsRef = useRef<HTMLDivElement>(null)

	// Функция для поиска адресов через Yandex Geocoder
	const searchAddresses = async (query: string) => {
		if (query.length < 3) {
			setSuggestions([])
			return
		}

		setIsLoading(true)
		try {
			const response = await fetch(
				`https://geocode-maps.yandex.ru/1.x/?apikey=73db7a2c-01f6-4977-9fad-b47694d9609b&geocode=${encodeURIComponent(query)}&format=json&results=5`
			)
			
			if (!response.ok) {
				throw new Error('Ошибка поиска адресов')
			}

			const data = await response.json()
			const geoObjects = data.response?.GeoObjectCollection?.featureMember || []
			
			const addresses: AddressSuggestion[] = geoObjects.map((item: any) => {
				const geoObject = item.GeoObject
				const address = geoObject.metaDataProperty.GeocoderMetaData.text
				const pos = geoObject.Point.pos.split(' ')
				// Yandex Geocoder returns [longitude, latitude], but Maps expects [latitude, longitude]
				const coordinates: [number, number] = [parseFloat(pos[1]), parseFloat(pos[0])]
				
				return {
					address,
					coordinates
				}
			})

			setSuggestions(addresses)
		} catch (error) {
			console.error('Ошибка поиска адресов:', error)
			setSuggestions([])
		} finally {
			setIsLoading(false)
		}
	}

	// Debounced search
	useEffect(() => {
		const timeoutId = setTimeout(() => {
			if (value.trim()) {
				searchAddresses(value)
			} else {
				setSuggestions([])
			}
		}, 300)

		return () => clearTimeout(timeoutId)
	}, [value])

	// Закрытие при клике вне компонента
	useEffect(() => {
		const handleClickOutside = (event: MouseEvent) => {
			if (
				suggestionsRef.current &&
				!suggestionsRef.current.contains(event.target as Node) &&
				inputRef.current &&
				!inputRef.current.contains(event.target as Node)
			) {
				setIsOpen(false)
			}
		}

		document.addEventListener('mousedown', handleClickOutside)
		return () => document.removeEventListener('mousedown', handleClickOutside)
	}, [])

	const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
		const newValue = e.target.value
		onChange(newValue)
		setIsOpen(true)
	}

	const handleSuggestionClick = (suggestion: AddressSuggestion) => {
		onChange(suggestion.address)
		onSelect(suggestion.address, suggestion.coordinates)
		setIsOpen(false)
	}

	const handleKeyDown = (e: React.KeyboardEvent) => {
		if (e.key === 'Escape') {
			setIsOpen(false)
		}
	}

	return (
		<div className="relative">
			{label && (
				<Label htmlFor="address-input" className="text-sm font-medium">
					{label}
				</Label>
			)}
			<div className="relative">
				<Input
					ref={inputRef}
					id="address-input"
					value={value}
					onChange={handleInputChange}
					onKeyDown={handleKeyDown}
					onFocus={() => setIsOpen(true)}
					placeholder={placeholder}
					className={`${error ? 'border-red-500' : ''} ${className || ''}`}
				/>
				<div className="absolute right-3 top-1/2 transform -translate-y-1/2">
					{isLoading ? (
						<div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary"></div>
					) : (
						<Search className="h-4 w-4 text-muted-foreground" />
					)}
				</div>
			</div>

			{error && <p className="text-sm text-red-500 mt-1">{error}</p>}

			{/* Выпадающий список предложений */}
			{isOpen && suggestions.length > 0 && (
				<div
					ref={suggestionsRef}
					className="absolute z-50 w-full mt-1 bg-background border border-border rounded-md shadow-lg max-h-60 overflow-y-auto"
				>
					{suggestions.map((suggestion, index) => (
						<div
							key={index}
							className="px-4 py-3 hover:bg-secondary cursor-pointer border-b border-border last:border-b-0"
							onClick={() => handleSuggestionClick(suggestion)}
						>
							<div className="flex items-center gap-2">
								<MapPin className="h-4 w-4 text-muted-foreground flex-shrink-0" />
								<span className="text-sm text-foreground truncate">
									{suggestion.address}
								</span>
							</div>
						</div>
					))}
				</div>
			)}

			{/* Сообщение если нет результатов */}
			{isOpen && value.length >= 3 && suggestions.length === 0 && !isLoading && (
				<div className="absolute z-50 w-full mt-1 bg-background border border-border rounded-md shadow-lg p-4">
					<div className="flex items-center gap-2 text-muted-foreground">
						<Search className="h-4 w-4" />
						<span className="text-sm">Адрес не найден</span>
					</div>
				</div>
			)}
		</div>
	)
}
