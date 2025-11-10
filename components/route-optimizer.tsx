'use client'

import { AddressList } from '@/components/address-list'
import { Meeting, MeetingList } from '@/components/meeting-list'
import { OptimizedRouteDisplay } from '@/components/optimized-route-display'
import { RouteEditor } from '@/components/route-editor'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { UnifiedForm } from '@/components/unified-form'
import { YandexMap } from '@/components/yandex-map'
import {
	Bookmark,
	Download,
	Loader2,
	Navigation,
	Settings,
	Star,
	Trash2,
	Upload,
} from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { toast } from 'sonner'
import * as XLSX from 'xlsx'

// Расширяем типы для window
declare global {
	interface Window {
		originalOptimizedRoute?: Address[]
	}
}

interface Address {
	id: string
	address: string
	coordinates?: [number, number]
}

interface ExcelLocation {
	object_number: string
	address: string
	latitude: number
	longitude: number
	work_start: string
	work_end: string
	lunch_start: string
	lunch_end: string
	client_level: string
}

interface OptimizationResult {
	optimized_addresses: string[]
	total_distance?: number
	total_time?: number
	savings?: {
		distance: number
		time: number
	}
	meetings_schedule?: {
		meeting_id: string
		address: string
		start_time: string
		end_time: string
		estimated_arrival: string
		status: 'on_time' | 'late' | 'early'
	}[]
}

interface SavedRoute {
	id: string
	name: string
	addresses: string[]
	createdAt: string
}

export function RouteOptimizer() {
	const [addresses, setAddresses] = useState<Address[]>([])
	const [excelLocations, setExcelLocations] = useState<ExcelLocation[]>([]) // Store Excel data for smart optimization
	const [meetings, setMeetings] = useState<Meeting[]>([])
	const [isOptimizing, setIsOptimizing] = useState(false)
	const [optimizedRoute, setOptimizedRoute] = useState<Address[]>([])
	const [routeStats, setRouteStats] = useState<{
		totalDistance?: number
		totalTime?: number
		savings?: { distance: number; time: number }
		meetingsSchedule?: OptimizationResult['meetings_schedule']
	}>({})
	const [savedRoutes, setSavedRoutes] = useState<SavedRoute[]>([])
	const [routeName, setRouteName] = useState('')
	const [showSaveDialog, setShowSaveDialog] = useState(false)
	const [editingMeeting, setEditingMeeting] = useState<Meeting | null>(null)
	const [clearMap, setClearMap] = useState(false)
	const [currentTime, setCurrentTime] = useState(new Date())
	const fileInputRef = useRef<HTMLInputElement>(null)

	// Working hours and lunch break settings
	const [workHours, setWorkHours] = useState({ start: '09:00', end: '18:00' })
	const [lunchBreak, setLunchBreak] = useState({ start: '13:00', end: '14:00' })
	const [showWorkHoursSettings, setShowWorkHoursSettings] = useState(false)

	// Мемоизированный список всех адресов (обычные + встречи)
	const allAddresses = useMemo(
		() => [
			...addresses,
			...meetings.map(meeting => ({
				id: meeting.id,
				address: meeting.address,
				coordinates: meeting.coordinates,
			})),
		],
		[addresses, meetings]
	)

	// Load saved routes from localStorage on mount
	useEffect(() => {
		const saved = localStorage.getItem('savedRoutes')
		if (saved) {
			try {
				setSavedRoutes(JSON.parse(saved))
			} catch (error) {
				console.error('Error loading saved routes:', error)
			}
		}
	}, [])

	// Update current time every minute
	useEffect(() => {
		const interval = setInterval(() => {
			setCurrentTime(new Date())
		}, 60000) // Update every minute

		return () => clearInterval(interval)
	}, [])

	const addAddress = (address: string) => {
		// Check for duplicates (case-insensitive and trimmed)
		const normalizedAddress = address.trim().toLowerCase()
		const isDuplicate = addresses.some(
			addr => addr.address.trim().toLowerCase() === normalizedAddress
		)

		if (isDuplicate) {
			toast.error('Этот адрес уже добавлен в список')
			return
		}

		const newAddr: Address = {
			id: Date.now().toString(),
			address: address,
		}
		setAddresses([...addresses, newAddr])
		// Clear optimized route when addresses change
		setOptimizedRoute([])
		setRouteStats({})
		// Clear Excel locations when manually adding addresses (not from Excel import)
		setExcelLocations([])
	}

	const addMeeting = (meetingData: Omit<Meeting, 'id'>) => {
		const newMeeting: Meeting = {
			...meetingData,
			id: Date.now().toString(),
		}
		setMeetings([...meetings, newMeeting])
		toast.success('Встреча добавлена!')
	}

	const updateMeeting = (updatedMeeting: Meeting) => {
		setMeetings(
			meetings.map(m => (m.id === updatedMeeting.id ? updatedMeeting : m))
		)
		setEditingMeeting(null)
		toast.success('Встреча обновлена!')
	}

	const removeMeeting = (id: string) => {
		setMeetings(meetings.filter(m => m.id !== id))
		toast.success('Встреча удалена!')
	}

	const editMeeting = (meeting: Meeting) => {
		setEditingMeeting(meeting)
	}

	const cancelEdit = () => {
		setEditingMeeting(null)
	}

	const importAddresses = async (
		event: React.ChangeEvent<HTMLInputElement>
	) => {
		const file = event.target.files?.[0]
		if (!file) return

		const fileExtension = file.name.split('.').pop()?.toLowerCase()

		try {
			let importedAddresses: string[] = []
			let excelLocations: ExcelLocation[] = []

			if (fileExtension === 'xls' || fileExtension === 'xlsx') {
				// Excel format - parse with xlsx library
				const arrayBuffer = await file.arrayBuffer()
				const workbook = XLSX.read(arrayBuffer, { type: 'array' })
				const sheetName = workbook.SheetNames[0]
				const worksheet = workbook.Sheets[sheetName]
				const jsonData: any[] = XLSX.utils.sheet_to_json(worksheet)

				// Parse Excel data
				excelLocations = jsonData.map((row, index) => ({
					object_number: String(
						row['Номер объекта'] || row['object_number'] || index + 1
					),
					address: String(row['Адрес объекта'] || row['address'] || ''),
					latitude: parseFloat(
						String(row['Географическая широта'] || row['latitude'] || 0)
					),
					longitude: parseFloat(
						String(row['Географическая долгота'] || row['longitude'] || 0)
					),
					work_start: String(
						row['Время начала рабочего дня'] || row['work_start'] || '09:00'
					),
					work_end: String(
						row['Время окончания рабочего дня'] || row['work_end'] || '18:00'
					),
					lunch_start: String(
						row['Время начала обеда'] || row['lunch_start'] || '13:00'
					),
					lunch_end: String(
						row['Время окончания обеда'] || row['lunch_end'] || '14:00'
					),
					client_level: String(
						row['Уровень клиента'] || row['client_level'] || 'Standart'
					),
				}))

				importedAddresses = excelLocations.map(loc => loc.address)

				toast.success(`Загружено ${importedAddresses.length} адресов из Excel`)
			} else if (fileExtension === 'json') {
				// JSON format
				const text = await file.text()
				const data = JSON.parse(text)
				if (Array.isArray(data)) {
					importedAddresses = data
				} else if (data.addresses && Array.isArray(data.addresses)) {
					importedAddresses = data.addresses
				} else {
					throw new Error('Неверный формат JSON файла')
				}
			} else if (fileExtension === 'csv') {
				// CSV format - split by lines and handle commas
				const text = await file.text()
				importedAddresses = text
					.split('\n')
					.map(line => line.trim())
					.filter(line => line.length > 0)
			} else if (fileExtension === 'txt') {
				// TXT format - one address per line
				const text = await file.text()
				importedAddresses = text
					.split('\n')
					.map(line => line.trim())
					.filter(line => line.length > 0)
			} else {
				toast.error(
					'Неподдерживаемый формат файла. Используйте XLS, XLSX, CSV, TXT или JSON.'
				)
				return
			}

			// ШАГ 1: Удаляем дубликаты ВНУТРИ самого файла
			const fileUniqueAddresses: string[] = []
			const seenInFile = new Set<string>()
			let duplicatesWithinFile = 0

			for (const address of importedAddresses) {
				const normalizedAddress = address.trim().toLowerCase()

				// Skip empty addresses
				if (!address || normalizedAddress === '') {
					continue
				}

				// Check if duplicate within the file itself
				if (seenInFile.has(normalizedAddress)) {
					duplicatesWithinFile++
					continue
				}

				fileUniqueAddresses.push(address)
				seenInFile.add(normalizedAddress)
			}

			// Показываем информацию о дубликатах внутри файла
			if (duplicatesWithinFile > 0) {
				toast.info(`Удалено ${duplicatesWithinFile} дубликатов внутри файла`)
			}

			// ШАГ 2: Проверяем очищенный список с существующими адресами
			const existingAddressesNormalized = addresses.map(addr =>
				addr.address.trim().toLowerCase()
			)
			const uniqueImportedAddresses: string[] = []
			let duplicatesWithExisting = 0

			for (const address of fileUniqueAddresses) {
				const normalizedAddress = address.trim().toLowerCase()

				// Check if already exists in current list
				if (existingAddressesNormalized.includes(normalizedAddress)) {
					duplicatesWithExisting++
					continue
				}

				uniqueImportedAddresses.push(address)
			}

			const totalDuplicates = duplicatesWithinFile + duplicatesWithExisting

			if (uniqueImportedAddresses.length === 0) {
				toast.info('Все адреса из файла уже присутствуют в списке')
				return
			}

			// Add unique imported addresses to the list
			const newAddresses = uniqueImportedAddresses.map((address, index) => ({
				id: `${Date.now()}-${index}`,
				address: address,
			}))

			setAddresses([...addresses, ...newAddresses])

			// If Excel data was imported, save it for smart optimization
			if (excelLocations.length > 0) {
				// Filter excel locations to only keep unique ones
				const uniqueExcelLocations = excelLocations.filter(loc =>
					uniqueImportedAddresses.includes(loc.address)
				)
				setExcelLocations(uniqueExcelLocations)
				console.log(
					'Excel locations saved for smart optimization:',
					uniqueExcelLocations
				)
			} else {
				// Clear excel locations if importing from non-Excel file
				if (fileExtension !== 'xls' && fileExtension !== 'xlsx') {
					setExcelLocations([])
				}
			}

			setOptimizedRoute([])
			setRouteStats({})

			// Итоговое сообщение
			if (totalDuplicates > 0) {
				const parts = []
				parts.push(`Импортировано ${newAddresses.length} адресов`)
				
				if (duplicatesWithinFile > 0) {
					parts.push(`удалено ${duplicatesWithinFile} дубликатов в файле`)
				}
				if (duplicatesWithExisting > 0) {
					parts.push(`пропущено ${duplicatesWithExisting} существующих`)
				}
				
				toast.success(parts.join(', '))
			} else {
				toast.success(`Успешно импортировано ${newAddresses.length} адресов`)
			}
		} catch (error) {
			console.error('Error importing file:', error)
			toast.error('Ошибка при чтении файла. Проверьте формат файла.')
		}

		// Reset file input
		if (fileInputRef.current) {
			fileInputRef.current.value = ''
		}
	}

	const removeAddress = (id: string) => {
		const addressToRemove = addresses.find(addr => addr.id === id)
		const updatedAddresses = addresses.filter(addr => addr.id !== id)

		setAddresses(updatedAddresses)
		setOptimizedRoute([])
		setRouteStats({})

		// Remove from Excel locations if it was from Excel import
		if (addressToRemove && excelLocations.length > 0) {
			const updatedExcelLocations = excelLocations.filter(
				loc => loc.address !== addressToRemove.address
			)
			setExcelLocations(updatedExcelLocations)
		}

		// Clear Excel locations if all addresses are removed
		if (updatedAddresses.length === 0) {
			setExcelLocations([])
		}
	}

	const handleAddressesGeocoded = useCallback(
		(geocodedAddresses: Address[]) => {
			setAddresses(prev => {
				return prev.map(addr => {
					const geocoded = geocodedAddresses.find(g => g.id === addr.id)
					return geocoded || addr
				})
			})
		},
		[]
	)

	// Функция для проверки попадания времени в рабочие часы и обед
	const checkTimeConstraints = (estimatedTime: Date) => {
		const hours = estimatedTime.getHours()
		const minutes = estimatedTime.getMinutes()
		const timeStr = `${hours.toString().padStart(2, '0')}:${minutes
			.toString()
			.padStart(2, '0')}`

		const warnings: string[] = []

		// Проверка рабочих часов
		if (timeStr < workHours.start || timeStr > workHours.end) {
			warnings.push(
				`⏰ Время ${timeStr} вне рабочих часов (${workHours.start}-${workHours.end})`
			)
		}

		// Проверка обеденного перерыва
		if (timeStr >= lunchBreak.start && timeStr < lunchBreak.end) {
			warnings.push(
				`🍽️ Время ${timeStr} попадает на обеденный перерыв (${lunchBreak.start}-${lunchBreak.end})`
			)
		}

		return warnings
	}

	const optimizeRoute = async () => {
		if (addresses.length < 2 && meetings.length === 0) {
			toast.error(
				'Добавьте минимум 2 адреса или встречи для оптимизации маршрута'
			)
			return
		}

		setIsOptimizing(true)

		// Clear previous results and force map clearing
		setOptimizedRoute([])
		setRouteStats({})
		setClearMap(true) // Trigger map clearing

		try {
			// Check if we have Excel data for smart optimization
			const useExcelOptimization = excelLocations.length > 0

			// Подготавливаем данные для отправки
			const requestData: any = {
				addresses: addresses.map(addr => addr.address),
			}

			// Если есть Excel данные, добавляем их
			if (useExcelOptimization) {
				requestData.locations = excelLocations
				console.log('Using Excel data for smart optimization:', excelLocations)
				toast.info(
					'Используется умная оптимизация с учетом времени работы и VIP статусов'
				)
			}

			// Если есть встречи, добавляем их в запрос
			if (meetings.length > 0) {
				requestData.meetings = meetings.map(meeting => ({
					id: meeting.id,
					address: meeting.address,
					title: meeting.title,
					start_time: meeting.startTime,
					end_time: meeting.endTime,
					duration: meeting.duration,
					priority: meeting.priority,
					coordinates: meeting.coordinates,
				}))
			}

		// Получаем базовый URL API из переменных окружения
		const apiUrl = process.env.NEXT_PUBLIC_API_URL || '/api'
		
		// Выбираем endpoint в зависимости от типа данных
		const endpoint = useExcelOptimization
			? `${apiUrl}/optimize-with-excel-data`
			: `${apiUrl}/optimize-with-meetings`

		// Используем соответствующий эндпоинт
		const response = await fetch(endpoint, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
				},
				body: JSON.stringify(requestData),
			})

			if (!response.ok) {
				const errorText = await response.text()
				console.error('Backend error:', errorText)
				throw new Error(
					`Ошибка оптимизации маршрута: ${response.status} - ${errorText}`
				)
			}

			const data = await response.json()

			// Используем координаты из ответа бэкенда
			const optimizedAddresses =
				data.optimized_route_with_coords?.map((item: any, index: number) => ({
					id: `opt-${index}`,
					address: item.address,
					coordinates: item.coordinates,
				})) ||
				data.optimized_addresses.map((addr: string, index: number) => {
					const found = addresses.find(a => a.address === addr)
					if (found) {
						return found
					}

					// Если адрес не найден в исходном списке, ищем в встречах
					const meetingFound = meetings.find(m => m.address === addr)
					if (meetingFound && meetingFound.coordinates) {
						return {
							id: `meeting-${meetingFound.id}`,
							address: addr,
							coordinates: meetingFound.coordinates,
						}
					}

					return { id: `opt-${index}`, address: addr }
				})

			// Фильтруем дубликаты в оптимизированном маршруте
			const uniqueOptimizedAddresses: Address[] = []
			const seenAddresses = new Set<string>()

			for (const addr of optimizedAddresses) {
				const addressKey = addr.address.toLowerCase().trim()
				if (!seenAddresses.has(addressKey)) {
					seenAddresses.add(addressKey)
					uniqueOptimizedAddresses.push(addr)
				}
			}

			console.log('RouteOptimizer - optimizedAddresses:', uniqueOptimizedAddresses)
			setOptimizedRoute(uniqueOptimizedAddresses)
			// Сохраняем оригинальный оптимизированный маршрут для сброса
			window.originalOptimizedRoute = [...uniqueOptimizedAddresses]
			setRouteStats({
				totalDistance: data.total_distance,
				totalTime: data.total_time,
				savings: data.savings,
				meetingsSchedule: data.meetings_schedule,
			})
			setClearMap(false) // Reset clear flag

			// Проверяем, попадает ли конец маршрута в рабочие часы/обед
			if (data.total_time) {
				const estimatedEndTime = new Date()
				estimatedEndTime.setSeconds(
					estimatedEndTime.getSeconds() + data.total_time
				)

				const timeWarnings = checkTimeConstraints(estimatedEndTime)

				if (timeWarnings.length > 0) {
					// Показываем предупреждения о времени
					setTimeout(() => {
						timeWarnings.forEach(warning => {
							toast.warning(warning, { duration: 6000 })
						})
					}, 500)
				}
			}

			// Показываем результат
			const message =
				meetings.length > 0
					? '🤖 Оптимизация с учетом встреч завершена! Маршрут построен с учетом времени и приоритетов'
					: '🤖 ML оптимизация завершена! Маршрут построен с учетом трафика'
			toast.success(message)
		} catch (error) {
			console.error('Error optimizing route:', error)
			setClearMap(false) // Reset clear flag on error
			toast.error(
				'Не удалось оптимизировать маршрут. Проверьте подключение к серверу.'
			)
		} finally {
			setIsOptimizing(false)
		}
	}

	const exportRoute = () => {
		const routeData = {
			addresses: addresses.map(a => a.address),
			optimizedRoute: optimizedRoute.map(a => a.address),
			stats: routeStats,
			exportedAt: new Date().toISOString(),
		}
		const blob = new Blob([JSON.stringify(routeData, null, 2)], {
			type: 'application/json',
		})
		const url = URL.createObjectURL(blob)
		const a = document.createElement('a')
		a.href = url
		a.download = `route-${Date.now()}.json`
		a.click()
		URL.revokeObjectURL(url)
		toast.success('Маршрут успешно экспортирован!')
	}

	const saveCurrentRoute = () => {
		if (!routeName.trim()) {
			toast.error('Введите название маршрута')
			return
		}

		if (addresses.length === 0) {
			toast.error('Добавьте хотя бы один адрес')
			return
		}

		// Remove duplicates from addresses before saving (shouldn't happen, but just in case)
		const uniqueAddresses = addresses
			.map(a => a.address)
			.filter(
				(address, index, self) =>
					self.findIndex(
						a => a.trim().toLowerCase() === address.trim().toLowerCase()
					) === index
			)

		const newRoute: SavedRoute = {
			id: Date.now().toString(),
			name: routeName.trim(),
			addresses: uniqueAddresses,
			createdAt: new Date().toISOString(),
		}

		const updatedRoutes = [...savedRoutes, newRoute]
		setSavedRoutes(updatedRoutes)
		localStorage.setItem('savedRoutes', JSON.stringify(updatedRoutes))

		setRouteName('')
		setShowSaveDialog(false)
		toast.success(`Маршрут "${newRoute.name}" сохранен в избранное!`)
	}

	const loadSavedRoute = (route: SavedRoute) => {
		const loadedAddresses = route.addresses.map((address, index) => ({
			id: `${Date.now()}-${index}`,
			address: address,
		}))

		setAddresses(loadedAddresses)
		setOptimizedRoute([])
		setRouteStats({})
		// Clear Excel locations when loading saved route (saved routes are not from Excel)
		setExcelLocations([])
		toast.success(`Маршрут "${route.name}" загружен!`)
	}

	const deleteSavedRoute = (routeId: string) => {
		const route = savedRoutes.find(r => r.id === routeId)
		if (!route) return

		const updatedRoutes = savedRoutes.filter(r => r.id !== routeId)
		setSavedRoutes(updatedRoutes)
		localStorage.setItem('savedRoutes', JSON.stringify(updatedRoutes))
		toast.success(`Маршрут "${route.name}" удален из избранного`)
	}

	const handleRouteChange = (newRoute: Address[]) => {
		setOptimizedRoute(newRoute)
		setClearMap(true) // Clear map when route is manually changed
		setTimeout(() => setClearMap(false), 100) // Reset flag after clearing
		toast.success('Маршрут обновлен!')
	}

	const resetToOptimized = () => {
		// Сохраняем оригинальный оптимизированный маршрут при первой оптимизации
		if (!window.originalOptimizedRoute) {
			window.originalOptimizedRoute = [...optimizedRoute]
		}

		// Восстанавливаем оригинальный маршрут
		if (
			window.originalOptimizedRoute &&
			window.originalOptimizedRoute.length > 0
		) {
			setOptimizedRoute([...window.originalOptimizedRoute])
			setClearMap(true) // Очищаем карту
			setTimeout(() => setClearMap(false), 100)
			toast.info('Маршрут сброшен к оптимизированному варианту')
		} else {
			toast.error('Нет сохраненного оптимизированного маршрута')
		}
	}

	return (
		<div className='min-h-screen bg-gradient-to-br from-background via-secondary/20 to-background'>
			{/* Header */}
			<header className='border-b border-border/50 bg-background/80 backdrop-blur-sm'>
				<div className='container mx-auto px-4 py-6'>
					<div className='flex items-center justify-between'>
						<div className='flex items-center gap-3'>
							<div className='flex h-12 w-12 items-center justify-center rounded-xl bg-primary'>
								<Navigation className='h-6 w-6 text-primary-foreground' />
							</div>
							<div>
								<h1 className='text-2xl font-bold text-foreground'>
									Центр-Инвест
								</h1>
								<p className='text-sm text-muted-foreground'>
									Оптимизация маршрутов
								</p>
							</div>
						</div>
						{optimizedRoute.length > 0 && (
							<div className='flex gap-2'>
								<Button variant='outline' size='sm' onClick={exportRoute}>
									<Download className='mr-2 h-4 w-4' />
									Экспорт
								</Button>
							</div>
						)}
					</div>
				</div>
			</header>

			{/* Hero Section */}
			<section className='container mx-auto px-4 py-12'>
				<div className='mx-auto max-w-4xl text-center'>
					<h2 className='text-balance text-4xl font-bold tracking-tight text-foreground sm:text-5xl'>
						Интеллектуальное управление временем
					</h2>
					<p className='mt-4 text-pretty text-lg leading-relaxed text-muted-foreground'>
						Предприниматель каждый день находится в постоянном движении: встречи
						с клиентами, решение задач в разных концах города, поездки для
						оформления документов. Оптимизируйте свои маршруты и экономьте самый
						ценный ресурс — время.
					</p>
				</div>
			</section>

			{/* Main Content */}
			<section className='container mx-auto px-4 pb-12'>
				<div className='mx-auto grid max-w-7xl gap-6 lg:grid-cols-2'>
					{/* Address and Meeting Management Panel */}
					<Card className='p-6 shadow-lg'>
						<div className='mb-6'>
							<h3 className='text-xl font-semibold text-foreground'>
								Управление маршрутом
							</h3>
							<p className='mt-1 text-sm text-muted-foreground'>
								Добавьте минимум 2 адреса или встречи для построения
								оптимального маршрута
							</p>
						</div>

						{/* Unified Form with Dropdown */}
						<div className='mb-4'>
							<UnifiedForm
								onAddAddress={addAddress}
								onAddMeeting={addMeeting}
								onUpdateMeeting={updateMeeting}
								editingMeeting={editingMeeting}
								onEditMeeting={editMeeting}
								onCancelEdit={cancelEdit}
							/>
						</div>

						{/* Import File */}
						<div className='mb-4'>
							<input
								ref={fileInputRef}
								type='file'
								accept='.xls,.xlsx,.csv,.txt,.json'
								onChange={importAddresses}
								className='hidden'
							/>
							<Button
								variant='outline'
								onClick={() => fileInputRef.current?.click()}
								className='w-full'
							>
								<Upload className='mr-2 h-4 w-4' />
								Импорт из файла (XLS, XLSX, CSV, TXT, JSON)
							</Button>
						</div>

						{/* Address List */}
						<div className='mb-6'>
							<AddressList
								addresses={addresses}
								onRemoveAddress={removeAddress}
							/>
						</div>

						{/* Meeting List */}
						{meetings.length > 0 && (
							<div className='mb-6'>
								<MeetingList
									meetings={meetings}
									onRemoveMeeting={removeMeeting}
									onEditMeeting={editMeeting}
									currentTime={currentTime}
								/>
							</div>
						)}

						{/* Save Route Section */}
						{(addresses.length > 0 || meetings.length > 0) && (
							<div className='mb-6'>
								{!showSaveDialog ? (
									<Button
										variant='outline'
										onClick={() => setShowSaveDialog(true)}
										className='w-full'
									>
										<Star className='mr-2 h-4 w-4' />
										Сохранить в избранное
									</Button>
								) : (
									<div className='space-y-2 rounded-lg border border-border bg-secondary/20 p-4'>
										<Label htmlFor='route-name' className='text-sm font-medium'>
											Название маршрута
										</Label>
										<Input
											id='route-name'
											placeholder='Например: Встречи по понедельникам'
											value={routeName}
											onChange={e => setRouteName(e.target.value)}
											onKeyDown={e => {
												if (e.key === 'Enter') saveCurrentRoute()
												if (e.key === 'Escape') setShowSaveDialog(false)
											}}
										/>
										<div className='flex gap-2'>
											<Button onClick={saveCurrentRoute} className='flex-1'>
												<Bookmark className='mr-2 h-4 w-4' />
												Сохранить
											</Button>
											<Button
												variant='outline'
												onClick={() => {
													setShowSaveDialog(false)
													setRouteName('')
												}}
											>
												Отмена
											</Button>
										</div>
									</div>
								)}
							</div>
						)}

						{/* Saved Routes List */}
						{savedRoutes.length > 0 && (
							<div className='mb-6'>
								<h4 className='mb-3 text-sm font-semibold text-foreground'>
									Избранные маршруты ({savedRoutes.length})
								</h4>
								<div className='space-y-2'>
									{savedRoutes.map(route => (
										<div
											key={route.id}
											className='flex items-center justify-between rounded-lg border border-border bg-secondary/10 p-3 transition-colors hover:bg-secondary/20'
										>
											<button
												onClick={() => loadSavedRoute(route)}
												className='flex-1 text-left'
											>
												<div className='font-medium text-foreground'>
													{route.name}
												</div>
												<div className='text-xs text-muted-foreground'>
													{route.addresses.length} адресов •{' '}
													{new Date(route.createdAt).toLocaleDateString(
														'ru-RU'
													)}
												</div>
											</button>
											<Button
												variant='ghost'
												size='sm'
												onClick={() => deleteSavedRoute(route.id)}
												className='ml-2 h-8 w-8 p-0 text-destructive hover:bg-destructive/10 hover:text-destructive'
											>
												<Trash2 className='h-4 w-4' />
											</Button>
										</div>
									))}
								</div>
							</div>
						)}

						{/* Working Hours Settings */}
						<div className='mb-4'>
							<Button
								onClick={() => setShowWorkHoursSettings(!showWorkHoursSettings)}
								variant='outline'
								className='w-full'
								size='sm'
							>
								<Settings className='mr-2 h-4 w-4' />
								Настройки рабочего времени
							</Button>

							{showWorkHoursSettings && (
								<div className='mt-3 space-y-3 rounded-lg border bg-muted/50 p-4'>
									<div>
										<Label className='text-sm font-medium'>Рабочие часы</Label>
										<div className='mt-2 grid grid-cols-2 gap-2'>
											<div>
												<Label className='text-xs text-muted-foreground'>
													Начало
												</Label>
												<Input
													type='time'
													value={workHours.start}
													onChange={e =>
														setWorkHours({
															...workHours,
															start: e.target.value,
														})
													}
													className='mt-1'
												/>
											</div>
											<div>
												<Label className='text-xs text-muted-foreground'>
													Конец
												</Label>
												<Input
													type='time'
													value={workHours.end}
													onChange={e =>
														setWorkHours({ ...workHours, end: e.target.value })
													}
													className='mt-1'
												/>
											</div>
										</div>
									</div>

									<div>
										<Label className='text-sm font-medium'>
											Обеденный перерыв
										</Label>
										<div className='mt-2 grid grid-cols-2 gap-2'>
											<div>
												<Label className='text-xs text-muted-foreground'>
													Начало
												</Label>
												<Input
													type='time'
													value={lunchBreak.start}
													onChange={e =>
														setLunchBreak({
															...lunchBreak,
															start: e.target.value,
														})
													}
													className='mt-1'
												/>
											</div>
											<div>
												<Label className='text-xs text-muted-foreground'>
													Конец
												</Label>
												<Input
													type='time'
													value={lunchBreak.end}
													onChange={e =>
														setLunchBreak({
															...lunchBreak,
															end: e.target.value,
														})
													}
													className='mt-1'
												/>
											</div>
										</div>
									</div>

									<div className='pt-2 text-xs text-muted-foreground'>
										💡 При оптимизации будет проверяться, попадает ли конец
										маршрута в рабочее время
									</div>
								</div>
							)}
						</div>

						<Button
							onClick={optimizeRoute}
							disabled={addresses.length + meetings.length < 2 || isOptimizing}
							className='w-full'
							size='lg'
						>
							{isOptimizing ? (
								<>
									<Loader2 className='mr-2 h-4 w-4 animate-spin' />
									Оптимизация...
								</>
							) : (
								<>
									<Navigation className='mr-2 h-4 w-4' />
									Оптимизировать маршрут
								</>
							)}
						</Button>
					</Card>

					{/* Map and Optimized Route Panel */}
					<Card className='p-6 shadow-lg'>
						<div className='mb-6'>
							<h3 className='text-xl font-semibold text-foreground'>
								Карта маршрута
							</h3>
							<p className='mt-1 text-sm text-muted-foreground'>
								Визуализация оптимального маршрута
							</p>
						</div>

						<div className='mb-6 aspect-square w-full overflow-hidden rounded-lg'>
							<YandexMap
								addresses={allAddresses}
								optimizedRoute={optimizedRoute}
								onAddressesGeocoded={handleAddressesGeocoded}
								clearMap={clearMap}
							/>
						</div>

						{optimizedRoute.length > 0 && (
							<div className='mb-6'>
								<RouteEditor
									route={optimizedRoute}
									onRouteChange={handleRouteChange}
									onReset={resetToOptimized}
								/>
							</div>
						)}

						<OptimizedRouteDisplay
							route={optimizedRoute}
							totalDistance={routeStats.totalDistance}
							totalTime={routeStats.totalTime}
							savings={routeStats.savings}
							meetingsSchedule={routeStats.meetingsSchedule}
						/>
					</Card>
				</div>
			</section>
		</div>
	)
}
