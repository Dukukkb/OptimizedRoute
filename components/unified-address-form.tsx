'use client'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Switch } from '@/components/ui/switch'
import { MapPin, Clock, Calendar, Plus, Edit } from 'lucide-react'
import { useState, useEffect } from 'react'
import { Meeting } from './meeting-form'

interface UnifiedAddressFormProps {
	onAddAddress: (address: string) => void
	onAddMeeting: (meeting: Omit<Meeting, 'id'>) => void
	onUpdateMeeting: (meeting: Meeting) => void
	editingMeeting: Meeting | null
	onEditMeeting: (meeting: Meeting) => void
	onCancelEdit: () => void
}

export function UnifiedAddressForm({ 
	onAddAddress, 
	onAddMeeting, 
	onUpdateMeeting, 
	editingMeeting, 
	onEditMeeting,
	onCancelEdit
}: UnifiedAddressFormProps) {
	const [address, setAddress] = useState(editingMeeting?.address || '')
	const [isMeeting, setIsMeeting] = useState(!!editingMeeting)
	const [title, setTitle] = useState(editingMeeting?.title || '')
	const [description, setDescription] = useState(editingMeeting?.description || '')
	const [startTime, setStartTime] = useState(editingMeeting?.startTime || '')
	const [endTime, setEndTime] = useState(editingMeeting?.endTime || '')
	const [duration, setDuration] = useState(editingMeeting?.duration || 60)

	const [errors, setErrors] = useState<Record<string, string>>({})

	// Обновляем форму при изменении editingMeeting
	useEffect(() => {
		if (editingMeeting) {
			setAddress(editingMeeting.address)
			setIsMeeting(true)
			setTitle(editingMeeting.title)
			setDescription(editingMeeting.description || '')
			setStartTime(editingMeeting.startTime)
			setEndTime(editingMeeting.endTime)
			setDuration(editingMeeting.duration)
		} else {
			setAddress('')
			setIsMeeting(false)
			setTitle('')
			setDescription('')
			setStartTime('')
			setEndTime('')
			setDuration(60)
		}
		setErrors({})
	}, [editingMeeting])

	const validateForm = () => {
		const newErrors: Record<string, string> = {}

		if (!address.trim()) {
			newErrors.address = 'Адрес обязателен'
		}

		if (isMeeting) {
			if (!title.trim()) {
				newErrors.title = 'Название встречи обязательно'
			}
			if (!startTime) {
				newErrors.startTime = 'Время начала обязательно'
			}
			if (!endTime) {
				newErrors.endTime = 'Время окончания обязательно'
			}
			if (startTime && endTime) {
				const start = new Date(`2000-01-01T${startTime}`)
				const end = new Date(`2000-01-01T${endTime}`)
				
				if (start >= end) {
					newErrors.endTime = 'Время окончания должно быть позже времени начала'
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
			if (endTime) {
				const newDuration = calculateDuration(value, endTime)
				if (newDuration > 0) {
					setDuration(newDuration)
				}
			}
		} else {
			setEndTime(value)
			if (startTime) {
				const newDuration = calculateDuration(startTime, value)
				if (newDuration > 0) {
					setDuration(newDuration)
				}
			}
		}
	}

	const handleSubmit = (e: React.FormEvent) => {
		e.preventDefault()
		
		if (!validateForm()) {
			return
		}

		if (isMeeting) {
			const meetingData = {
				address: address.trim(),
				title: title.trim(),
				description: description.trim() || undefined,
				startTime,
				endTime,
				duration: calculateDuration(startTime, endTime),
				priority: 'medium' as const,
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
		setIsMeeting(false)
		setTitle('')
		setDescription('')
		setStartTime('')
		setEndTime('')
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
				{/* Address Field */}
				<div>
					<Label htmlFor="address" className="text-sm font-medium">
						Адрес *
					</Label>
					<Input
						id="address"
						placeholder="Введите адрес"
						value={address}
						onChange={(e) => setAddress(e.target.value)}
						className={errors.address ? 'border-red-500' : ''}
					/>
					{errors.address && <p className="text-sm text-red-500 mt-1">{errors.address}</p>}
				</div>

				{/* Meeting Toggle */}
				<div className="flex items-center space-x-2">
					<Switch
						id="is-meeting"
						checked={isMeeting}
						onCheckedChange={setIsMeeting}
					/>
					<Label htmlFor="is-meeting" className="text-sm font-medium">
						Это встреча с временными рамками
					</Label>
				</div>

				{/* Meeting Fields */}
				{isMeeting && (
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
						{editingMeeting ? 'Обновить' : isMeeting ? 'Добавить встречу' : 'Добавить адрес'}
					</Button>
					{editingMeeting && (
						<Button 
							type="button" 
							variant="outline" 
							onClick={() => {
								onCancelEdit()
								setAddress('')
								setIsMeeting(false)
								setTitle('')
								setDescription('')
								setStartTime('')
								setEndTime('')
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
