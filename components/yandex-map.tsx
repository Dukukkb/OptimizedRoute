'use client'

import { Loader2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'

interface Address {
	id: string
	address: string
	coordinates?: [number, number]
}

interface YandexMapProps {
	addresses: Address[]
	optimizedRoute: Address[]
	onAddressesGeocoded?: (addresses: Address[]) => void
	clearMap?: boolean // New prop to force map clearing
}

declare global {
	interface Window {
		ymaps: any
	}
}

export function YandexMap({
	addresses,
	optimizedRoute,
	onAddressesGeocoded,
	clearMap,
}: YandexMapProps) {
	const mapRef = useRef<HTMLDivElement>(null)
	const mapInstanceRef = useRef<any>(null)
	const [isLoading, setIsLoading] = useState(true)
	const [error, setError] = useState<string | null>(null)
	const geocodedAddressesRef = useRef<Set<string>>(new Set())
	const isDrawingRouteRef = useRef<boolean>(false) // Флаг для предотвращения одновременного рисования
	const userMovedMapRef = useRef<boolean>(false) // Флаг для отслеживания перемещения карты пользователем
	const lastRouteHashRef = useRef<string>('') // Хеш последнего маршрута для сравнения

	useEffect(() => {
		const apiKey =
			process.env.NEXT_PUBLIC_YANDEX_MAPS_API_KEY ||
			'73db7a2c-01f6-4977-9fad-b47694d9609b'

		if (!apiKey) {
			setError('API ключ Яндекс.Карт не найден')
			setIsLoading(false)
			return
		}

		if (!window.ymaps) {
			const script = document.createElement('script')
			script.src = `https://api-maps.yandex.ru/2.1/?apikey=${apiKey}&lang=ru_RU`
			script.async = true
			script.onload = () => {
				window.ymaps.ready(() => {
					initMap()
				})
			}
			script.onerror = () => {
				setError('Не удалось загрузить Яндекс.Карты')
				setIsLoading(false)
			}
			document.head.appendChild(script)
		} else {
			window.ymaps.ready(() => {
				initMap()
			})
		}

		return () => {
			if (mapInstanceRef.current) {
				try {
					mapInstanceRef.current.destroy()
					mapInstanceRef.current = null
				} catch (err) {
					console.error('[v0] Error destroying map:', err)
				}
			}
		}
	}, [])

		const initMap = () => {
		if (!mapRef.current) return

		try {
			const map = new window.ymaps.Map(mapRef.current, {
				center: [47.2357, 39.7015],
				zoom: 11,
				controls: ['zoomControl', 'fullscreenControl'],
			})

			// Отслеживаем перемещение карты пользователем
			map.events.add('actionend', () => {
				userMovedMapRef.current = true
			})

			mapInstanceRef.current = map
			setIsLoading(false)
		} catch (err) {
			console.error('[v0] Error initializing map:', err)
			setError('Ошибка инициализации карты')
			setIsLoading(false)
		}
	}

	// Force clear map when clearMap prop changes
	useEffect(() => {
		if (clearMap && mapInstanceRef.current) {
			mapInstanceRef.current.geoObjects.removeAll()
			geocodedAddressesRef.current.clear()
			// Сбрасываем флаг перемещения карты при очистке
			userMovedMapRef.current = false
		}
	}, [clearMap])

	// Сбрасываем флаг перемещения карты при изменении адресов
	useEffect(() => {
		userMovedMapRef.current = false
	}, [addresses])

	useEffect(() => {
		if (!mapInstanceRef.current || !window.ymaps) return

		// Если есть оптимизированный маршрут, не показываем обычные адреса
		if (optimizedRoute.length >= 2) {
			console.log(
				'YandexMap - Skipping regular addresses because optimized route exists'
			)
			return
		}

		const geocodeAddresses = async () => {
			const map = mapInstanceRef.current

			// Only clear if we need to update addresses
			const needsUpdate = addresses.some(
				a => !geocodedAddressesRef.current.has(a.id)
			)

			if (!needsUpdate) return

			map.geoObjects.removeAll()
			geocodedAddressesRef.current.clear()

			if (addresses.length === 0) return

			const geocodedAddresses: Address[] = []

			for (let i = 0; i < addresses.length; i++) {
				const addr = addresses[i]
				try {
					const result = await window.ymaps.geocode(addr.address)
					const firstGeoObject = result.geoObjects.get(0)

					if (firstGeoObject) {
						const coords = firstGeoObject.geometry.getCoordinates()
						geocodedAddresses.push({
							...addr,
							coordinates: coords as [number, number],
						})
						geocodedAddressesRef.current.add(addr.id)

						const placemark = new window.ymaps.Placemark(
							coords,
							{
								balloonContent: `<strong>${i + 1}. ${addr.address}</strong>`,
								iconContent: String(i + 1),
							},
							{
								preset: 'islands#blueStretchyIcon',
							}
						)
						map.geoObjects.add(placemark)
					}
				} catch (err) {
					console.error(`[v0] Error geocoding address: ${addr.address}`, err)
				}
			}

			if (onAddressesGeocoded && geocodedAddresses.length > 0) {
				onAddressesGeocoded(geocodedAddresses)
			}

			if (geocodedAddresses.length > 0) {
				try {
					const firstCoord = geocodedAddresses[0].coordinates!
					map.setCenter(firstCoord, 12, {
						duration: 300,
					})
				} catch (err) {
					console.error('[v0] Error centering map:', err)
				}
			}
		}

		geocodeAddresses()
	}, [addresses, onAddressesGeocoded, optimizedRoute.length])

	// Draw optimized route
	useEffect(() => {
		if (!mapInstanceRef.current || !window.ymaps || optimizedRoute.length < 2) {
			console.log('YandexMap - Skipping route draw:', {
				hasMap: !!mapInstanceRef.current,
				hasYmaps: !!window.ymaps,
				routeLength: optimizedRoute.length,
			})
			return
		}

		const drawRoute = async () => {
			// Предотвращаем одновременное рисование
			if (isDrawingRouteRef.current) {
				console.log('YandexMap - Already drawing route, skipping...')
				return
			}

			isDrawingRouteRef.current = true
			console.log('YandexMap - Starting new route drawing process')

			const map = mapInstanceRef.current

			try {
				// Полностью очищаем карту от всех объектов (и маршрутов, и меток)
				map.geoObjects.removeAll()
				console.log('YandexMap - Map cleared completely')

				// Даем небольшую задержку для завершения очистки
				await new Promise(resolve => setTimeout(resolve, 50))
			} catch (err) {
				console.error('[v0] Error clearing map:', err)
			}

			console.log('YandexMap - Starting route drawing for:', optimizedRoute)

			// Геокодируем все адреса из optimizedRoute
			const geocodePromises = optimizedRoute.map(async (addr, index) => {
				if (addr.coordinates) {
					console.log(
						`YandexMap - Using existing coordinates for ${addr.address}:`,
						addr.coordinates
					)
					return { coords: addr.coordinates, index, address: addr.address }
				}

				try {
					console.log(`YandexMap - Geocoding ${addr.address}...`)
					const result = await window.ymaps.geocode(addr.address)
					const firstGeoObject = result.geoObjects.get(0)
					if (firstGeoObject) {
						const coords = firstGeoObject.geometry.getCoordinates()
						console.log(`YandexMap - Geocoded ${addr.address}:`, coords)
						return { coords, index, address: addr.address }
					}
				} catch (err) {
					console.error(`Error geocoding ${addr.address}:`, err)
				}
				return null
			})

			const geocodedResults = await Promise.all(geocodePromises)
			const validResults = geocodedResults.filter(result => result !== null)

			console.log('YandexMap - Geocoded results:', validResults)

			if (validResults.length < 2) {
				console.log(
					'YandexMap - Not enough valid coordinates after geocoding:',
					validResults.length
				)
				return
			}

			// Сортируем по индексу, чтобы сохранить порядок маршрута
			validResults.sort((a, b) => a!.index - b!.index)
			const routeCoords = validResults.map(result => result!.coords)

			// Добавляем метки для каждой точки маршрута
			validResults.forEach((result, idx) => {
				if (result) {
					const placemark = new window.ymaps.Placemark(
						result.coords,
						{
							balloonContent: `<strong>${idx + 1}. ${result.address}</strong>`,
							iconContent: String(idx + 1),
						},
						{
							preset: 'islands#blueStretchyIcon',
						}
					)
					map.geoObjects.add(placemark)
				}
			})

			console.log('YandexMap - Final route coordinates:', routeCoords)

			// Отладочная информация о координатах
			routeCoords.forEach((coord, index) => {
				console.log(
					`YandexMap - Point ${index + 1}: [${coord[0]}, ${coord[1]}]`
				)
			})

			try {
				console.log('YandexMap - Drawing route with coordinates:', routeCoords)
				console.log(
					`YandexMap - Total points for routing: ${routeCoords.length}`
				)

				const multiRoute = new window.ymaps.multiRouter.MultiRoute(
					{
						referencePoints: routeCoords,
						params: {
							routingMode: 'auto',
							avoidTrafficJams: false, // Don't avoid traffic to get straighter routes
						},
					},
					{
						routeActiveStrokeWidth: 6,
						routeActiveStrokeColor: '#3b82f6',
						wayPointVisible: false, // Hide waypoint markers (we have our own)
					}
				)

				// Listen for route building events
				multiRoute.model.events.add('requestsuccess', () => {
					console.log('YandexMap - Route built successfully!')
					const routes = multiRoute.getRoutes()
					console.log(
						`YandexMap - Number of alternative routes: ${routes.getLength()}`
					)
					if (routes.getLength() > 0) {
						const activeRoute = multiRoute.getActiveRoute()
						const waypointsCount =
							activeRoute.properties.get('waypoints').length
						console.log('YandexMap - Active route waypoints:', waypointsCount)

						// Check if all points were included in the route
						if (waypointsCount < routeCoords.length) {
							console.warn(
								`YandexMap - Route skipped ${
									routeCoords.length - waypointsCount
								} points!`
							)
							console.log(
								'YandexMap - Adding direct lines between all points as fallback...'
							)

							// Remove the partial route
							map.geoObjects.remove(multiRoute)

							// Draw polyline connecting all points
							const polyline = new window.ymaps.Polyline(
								routeCoords,
								{},
								{
									strokeColor: '#3b82f6',
									strokeWidth: 4,
									strokeOpacity: 0.8,
								}
							)
							map.geoObjects.add(polyline)
							console.log(
								'YandexMap - Polyline with all points added successfully'
							)

							// Center map on all points
							map.setBounds(routeCoords, {
								checkZoomRange: true,
								zoomMargin: 50,
							})
						}
					}
				})

				multiRoute.model.events.add('requestfail', (error: any) => {
					console.error('YandexMap - Route building FAILED:', error)
					console.log('YandexMap - Falling back to polyline...')

					// Remove the failed route
					map.geoObjects.remove(multiRoute)

					// Draw polyline connecting all points
					const polyline = new window.ymaps.Polyline(
						routeCoords,
						{},
						{
							strokeColor: '#3b82f6',
							strokeWidth: 4,
							strokeOpacity: 0.8,
						}
					)
					map.geoObjects.add(polyline)
					console.log('YandexMap - Polyline fallback added')

					// Center map on all points
					map.setBounds(routeCoords, {
						checkZoomRange: true,
						zoomMargin: 50,
					})
				})

				map.geoObjects.add(multiRoute)
				console.log('YandexMap - Route added to map successfully')

				// Центрируем карту на маршруте только если пользователь не перемещал карту
				if (routeCoords.length > 0 && !userMovedMapRef.current) {
					console.log('YandexMap - Centering map on route...')
					try {
						const bounds = multiRoute.getBounds()
						if (bounds) {
							console.log('YandexMap - Using route bounds:', bounds)
							map.setBounds(bounds, {
								checkZoomRange: true,
								zoomMargin: 20,
							})
						} else {
							console.log(
								'YandexMap - Route bounds not available, using coordinates'
							)
							// Если границы маршрута недоступны, центрируем на всех точках
							map.setBounds(routeCoords, {
								checkZoomRange: true,
								zoomMargin: 20,
							})
						}
					} catch (err) {
						console.error('[v0] Error centering map:', err)
						// Fallback: центрируем на первой точке
						console.log(
							'YandexMap - Fallback: centering on first point:',
							routeCoords[0]
						)
						map.setCenter(routeCoords[0], 12)
					}

					// Дополнительная проверка через задержку для случаев, когда маршрут еще строится
					setTimeout(() => {
						if (!userMovedMapRef.current) {
							try {
								const bounds = multiRoute.getBounds()
								if (bounds) {
									map.setBounds(bounds, {
										checkZoomRange: true,
										zoomMargin: 20,
									})
								}
							} catch (err) {
								console.error('[v0] Error in delayed centering:', err)
							}
						}
					}, 2000)
				} else if (userMovedMapRef.current) {
					console.log('YandexMap - User moved map, skipping auto-centering')
				}
			} catch (err) {
				console.error('[v0] Error drawing route:', err)
			} finally {
				// Сбрасываем флаг после завершения рисования
				isDrawingRouteRef.current = false
				console.log('YandexMap - Route drawing process completed')
			}
		}

		drawRoute()
	}, [optimizedRoute, clearMap])

	if (error) {
		return (
			<div className='flex h-full w-full items-center justify-center rounded-lg border border-border bg-muted'>
				<div className='text-center'>
					<p className='text-sm text-destructive'>{error}</p>
					<p className='mt-2 text-xs text-muted-foreground'>
						Проверьте подключение к интернету
					</p>
				</div>
			</div>
		)
	}

	return (
		<div className='relative h-full w-full'>
			{isLoading && (
				<div className='absolute inset-0 z-10 flex items-center justify-center rounded-lg bg-muted'>
					<div className='flex flex-col items-center gap-2'>
						<Loader2 className='h-8 w-8 animate-spin text-primary' />
						<p className='text-sm text-muted-foreground'>Загрузка карты...</p>
					</div>
				</div>
			)}
			<div ref={mapRef} className='h-full w-full rounded-lg' />
		</div>
	)
}
