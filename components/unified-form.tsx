'use client'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { AddressAutocomplete } from '@/components/address-autocomplete'
import { MapPin, Clock, Calendar, Plus, Edit, ChevronDown } from 'lucide-react'
import { useState, useEffect } from 'react'
import { Meeting } from './meeting-form'

interface UnifiedFormProps {
	onAddAddress: (address: string) => void
	onAddMeeting: (meeting: Omit<Meeting, 'id'>) => void
	onUpdateMeeting: (meeting: Meeting) => void
	editingMeeting: Meeting | null
	onEditMeeting: (meeting: Meeting) => void
	onCancelEdit: () => void
}

export function UnifiedForm({ 
	onAddAddress, 
	onAddMeeting, 
	onUpdateMeeting, 
	editingMeeting, 
	onEditMeeting,
	onCancelEdit
}: UnifiedFormProps) {
	const [address, setAddress] = useState(editingMeeting?.address || '')
	const [coordinates, setCoordinates] = useState<[number, number] | undefined>(editingMeeting?.coordinates)
	const [type, setType] = useState<'address' | 'meeting'>('address')
	const [title, setTitle] = useState(editingMeeting?.title || '')
	const [description, setDescription] = useState(editingMeeting?.description || '')
	const [startTime, setStartTime] = useState(editingMeeting?.startTime || '09:00')
	const [endTime, setEndTime] = useState(editingMeeting?.endTime || '10:00')
	const [duration, setDuration] = useState(editingMeeting?.duration || 60)

	const [errors, setErrors] = useState<Record<string, string>>({})

	// Обновляем форму при изменении editingMeeting
	useEffect(() => {
		if (editingMeeting) {
			setAddress(editingMeeting.address)
			setCoordinates(editingMeeting.coordinates)
			setType('meeting')
			setTitle(editingMeeting.title)
			setDescription(editingMeeting.description || '')
			setStartTime(editingMeeting.startTime)
			setEndTime(editingMeeting.endTime)
			setDuration(editingMeeting.duration)
		} else {
			setAddress('')
			setCoordinates(undefined)
			setType('address')
			setTitle('')
			setDescription('')
			setStartTime('09:00')
			setEndTime('10:00')
			setDuration(60)
		}
		setErrors({})
	}, [editingMeeting])

	const validateForm = () => {
		const newErrors: Record<string, string> = {}

		if (!address.trim()) {
			newErrors.address = 'Адрес обязателен'
		}

		if (type === 'meeting') {
			if (!title.trim()) {
				newErrors.title = 'Название встречи обязательно'
			}
			if (!startTime) {
				newErrors.startTime = 'Время начала обязательно'
			}
			if (!endTime) {
				newErrors.endTime = 'Время окончания обязательно'
			}
			// Валидация времени только при отправке формы
			if (startTime && endTime && startTime.length === 5 && endTime.length === 5) {
				const start = new Date(`2000-01-01T${startTime}`)
				const end = new Date(`2000-01-01T${endTime}`)
				
				// Проверяем, что даты валидны
				if (!isNaN(start.getTime()) && !isNaN(end.getTime())) {
					if (start >= end) {
						newErrors.endTime = 'Время окончания должно быть позже времени начала'
					}
				}
			}
		}

		setErrors(newErrors)
		return Object.keys(newErrors).length === 0
	}

	const calculateDuration = (startTime: string, endTime: string) => {
		const start = new Date(`2000-01-01T${startTime}`)
		const end = new Date(`2000-01-01T${endTime}`)
		return Math.round((end.getTime() - start.getTime()) / (1000 * 60))
	}

	const handleTimeChange = (field: 'startTime' | 'endTime', value: string) => {
		if (field === 'startTime') {
			setStartTime(value)
			// Очищаем ошибку при изменении времени начала
			if (errors.endTime) {
				setErrors(prev => ({ ...prev, endTime: '' }))
			}
			// Если время начала изменилось и время окончания стало раньше, автоматически корректируем
			if (endTime && value.length === 5) {
				const start = new Date(`2000-01-01T${value}`)
				const end = new Date(`2000-01-01T${endTime}`)
				
				if (start >= end) {
					// Добавляем 1 час к времени начала
					const newEnd = new Date(start.getTime() + 60 * 60 * 1000)
					const newEndTime = newEnd.toTimeString().slice(0, 5)
					setEndTime(newEndTime)
					setDuration(60) // 1 час по умолчанию
				} else {
					const newDuration = calculateDuration(value, endTime)
					if (newDuration > 0) {
						setDuration(newDuration)
					}
				}
			}
		} else {
			setEndTime(value)
			// Очищаем ошибку при изменении времени окончания
			if (errors.endTime) {
				setErrors(prev => ({ ...prev, endTime: '' }))
			}
			if (startTime && value.length === 5) {
				const newDuration = calculateDuration(startTime, value)
				if (newDuration > 0) {
					setDuration(newDuration)
				}
			}
		}
	}

	const handleTimeBlur = (field: 'startTime' | 'endTime') => {
		// Валидация только при потере фокуса
		if (field === 'endTime' && startTime && endTime && startTime.length === 5 && endTime.length === 5) {
			const start = new Date(`2000-01-01T${startTime}`)
			const end = new Date(`2000-01-01T${endTime}`)
			
			if (!isNaN(start.getTime()) && !isNaN(end.getTime()) && start >= end) {
				setErrors(prev => ({ ...prev, endTime: 'Время окончания должно быть позже времени начала' }))
			}
		}
	}

	const handleAddressSelect = (selectedAddress: string, selectedCoordinates?: [number, number]) => {
		setAddress(selectedAddress)
		setCoordinates(selectedCoordinates)
	}

	const handleSubmit = (e: React.FormEvent) => {
		e.preventDefault()
		
		if (!validateForm()) {
			return
		}

		if (type === 'meeting') {
			const meetingData = {
				address: address.trim(),
				title: title.trim(),
				description: description.trim() || undefined,
				startTime,
				endTime,
				duration: calculateDuration(startTime, endTime),
				priority: 'medium' as const,
				coordinates,
			}

			if (editingMeeting) {
				onUpdateMeeting({
					...editingMeeting,
					...meetingData,
				})
			} else {
				onAddMeeting(meetingData)
			}
		} else {
			onAddAddress(address.trim())
		}

		// Сброс формы
		setAddress('')
		setCoordinates(undefined)
		setType('address')
		setTitle('')
		setDescription('')
		setStartTime('09:00')
		setEndTime('10:00')
		setDuration(60)
		setErrors({})
	}

	const handleEdit = () => {
		if (editingMeeting) {
			onEditMeeting(editingMeeting)
		}
	}

	return (
		<div className="space-y-4 p-4 border rounded-lg bg-card">
			<div className="flex items-center justify-between">
				<h3 className="text-lg font-semibold flex items-center gap-2">
					<MapPin className="h-5 w-5" />
					{editingMeeting ? 'Редактировать' : 'Добавить адрес или встречу'}
				</h3>
				{editingMeeting && (
					<Button variant="ghost" size="sm" onClick={handleEdit}>
						<Edit className="h-4 w-4" />
					</Button>
				)}
			</div>

			<form onSubmit={handleSubmit} className="space-y-4">
				{/* Address Field with Autocomplete */}
				<div>
					<AddressAutocomplete
						value={address}
						onChange={setAddress}
						onSelect={handleAddressSelect}
						placeholder="Введите адрес"
						label="Адрес *"
						error={errors.address}
					/>
				</div>

				{/* Type Selection Dropdown */}
				<div>
					<Label htmlFor="type" className="text-sm font-medium">
						Тип
					</Label>
					<Select value={type} onValueChange={(value: 'address' | 'meeting') => setType(value)}>
						<SelectTrigger className="w-full">
							<SelectValue placeholder="Выберите тип" />
						</SelectTrigger>
						<SelectContent>
							<SelectItem value="address">
								<div className="flex items-center gap-2">
									<MapPin className="h-4 w-4" />
									Обычный адрес
								</div>
							</SelectItem>
							<SelectItem value="meeting">
								<div className="flex items-center gap-2">
									<Calendar className="h-4 w-4" />
									Встреча с временными рамками
								</div>
							</SelectItem>
						</SelectContent>
					</Select>
				</div>

				{/* Meeting Fields - появляются только при выборе встречи */}
				{type === 'meeting' && (
					<div className="space-y-4 p-4 bg-secondary/20 rounded-lg">
						<div>
							<Label htmlFor="title" className="text-sm font-medium">
								Название встречи *
							</Label>
							<Input
								id="title"
								placeholder="Например: Встреча с клиентом"
								value={title}
								onChange={(e) => setTitle(e.target.value)}
								className={errors.title ? 'border-red-500' : ''}
							/>
							{errors.title && <p className="text-sm text-red-500 mt-1">{errors.title}</p>}
						</div>

						<div>
							<Label htmlFor="description" className="text-sm font-medium">
								Описание (необязательно)
							</Label>
							<Textarea
								id="description"
								placeholder="Дополнительная информация о встрече"
								value={description}
								onChange={(e) => setDescription(e.target.value)}
								rows={2}
							/>
						</div>

						<div className="grid grid-cols-2 gap-4">
							<div>
								<Label htmlFor="startTime" className="text-sm font-medium">
									Время начала *
								</Label>
								<Input
									id="startTime"
									type="time"
									value={startTime}
									onChange={(e) => handleTimeChange('startTime', e.target.value)}
									onBlur={() => handleTimeBlur('startTime')}
									className={errors.startTime ? 'border-red-500' : ''}
								/>
								{errors.startTime && <p className="text-sm text-red-500 mt-1">{errors.startTime}</p>}
							</div>

							<div>
								<Label htmlFor="endTime" className="text-sm font-medium">
									Время окончания *
								</Label>
								<Input
									id="endTime"
									type="time"
									value={endTime}
									onChange={(e) => handleTimeChange('endTime', e.target.value)}
									onBlur={() => handleTimeBlur('endTime')}
									className={errors.endTime ? 'border-red-500' : ''}
								/>
								{errors.endTime && <p className="text-sm text-red-500 mt-1">{errors.endTime}</p>}
							</div>
						</div>

						{startTime && endTime && (
							<div className="p-3 bg-background rounded-lg">
								<p className="text-sm text-muted-foreground flex items-center gap-2">
									<Clock className="h-4 w-4" />
									Продолжительность: {calculateDuration(startTime, endTime)} минут
								</p>
							</div>
						)}
					</div>
				)}

				<div className="flex gap-2 pt-4">
					<Button type="submit" className="flex-1">
						<Plus className="mr-2 h-4 w-4" />
						{editingMeeting ? 'Обновить' : type === 'meeting' ? 'Добавить встречу' : 'Добавить адрес'}
					</Button>
					{editingMeeting && (
						<Button 
							type="button" 
							variant="outline" 
							onClick={() => {
								onCancelEdit()
								setAddress('')
								setCoordinates(undefined)
								setType('address')
								setTitle('')
								setDescription('')
								setStartTime('09:00')
								setEndTime('10:00')
								setDuration(60)
								setErrors({})
							}}
						>
							Отмена
						</Button>
					)}
				</div>
			</form>
		</div>
	)
}
