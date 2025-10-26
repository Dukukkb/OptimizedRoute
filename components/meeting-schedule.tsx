'use client'

import { Card } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Calendar, Clock, MapPin, CheckCircle, AlertCircle, XCircle } from 'lucide-react'

interface MeetingScheduleItem {
	meeting_id: string
	address: string
	start_time: string
	end_time: string
	estimated_arrival: string
	status: 'on_time' | 'late' | 'early'
}

interface MeetingScheduleProps {
	schedule: MeetingScheduleItem[]
}

export function MeetingSchedule({ schedule }: MeetingScheduleProps) {
	if (!schedule || schedule.length === 0) {
		return null
	}

	const getStatusIcon = (status: string) => {
		switch (status) {
			case 'on_time':
				return <CheckCircle className="h-4 w-4 text-green-600" />
			case 'late':
				return <AlertCircle className="h-4 w-4 text-red-600" />
			case 'early':
				return <Clock className="h-4 w-4 text-blue-600" />
			default:
				return <XCircle className="h-4 w-4 text-gray-600" />
		}
	}

	const getStatusColor = (status: string) => {
		switch (status) {
			case 'on_time':
				return 'bg-green-100 text-green-800 border-green-200'
			case 'late':
				return 'bg-red-100 text-red-800 border-red-200'
			case 'early':
				return 'bg-blue-100 text-blue-800 border-blue-200'
			default:
				return 'bg-gray-100 text-gray-800 border-gray-200'
		}
	}

	const getStatusLabel = (status: string) => {
		switch (status) {
			case 'on_time':
				return 'Вовремя'
			case 'late':
				return 'Опоздание'
			case 'early':
				return 'Рано'
			default:
				return 'Неизвестно'
		}
	}

	const formatTime = (timeString: string) => {
		if (!timeString || timeString === "undefined" || timeString === "В любое время") {
			return "В любое время"
		}
		if (timeString === "Уже на месте") {
			return timeString
		}
		const [hours, minutes] = timeString.split(':')
		return `${hours}:${minutes}`
	}

	return (
		<Card className="p-6">
			<div className="mb-4">
				<h3 className="text-lg font-semibold flex items-center gap-2">
					<Calendar className="h-5 w-5" />
					Расписание встреч
				</h3>
				<p className="text-sm text-muted-foreground">
					Оптимизированное расписание с учетом времени и трафика
				</p>
			</div>

			<div className="space-y-3">
				{schedule.map((item, index) => (
					<div
						key={item.meeting_id}
						className={`p-4 rounded-lg border transition-colors ${
							item.status === 'late' 
								? 'border-red-200 bg-red-50' 
								: item.status === 'on_time'
								? 'border-green-200 bg-green-50'
								: 'border-blue-200 bg-blue-50'
						}`}
					>
						<div className="flex items-start justify-between">
							<div className="flex-1 min-w-0">
								<div className="flex items-center gap-2 mb-2">
									<span className="text-sm font-medium text-muted-foreground">
										#{index + 1}
									</span>
									<Badge 
										variant="outline" 
										className={`text-xs ${getStatusColor(item.status)}`}
									>
										{getStatusIcon(item.status)}
										<span className="ml-1">{getStatusLabel(item.status)}</span>
									</Badge>
								</div>

								<div className="space-y-1 text-sm">
									<div className="flex items-center gap-2">
										<MapPin className="h-4 w-4 flex-shrink-0 text-muted-foreground" />
										<span className="font-medium">{item.address}</span>
									</div>

									<div className="flex items-center gap-2">
										<Clock className="h-4 w-4 flex-shrink-0 text-muted-foreground" />
										<span>
											{item.start_time === "В любое время" || item.start_time === "undefined" 
												? "В любое время" 
												: item.start_time} - {item.end_time === "В любое время" || item.end_time === "undefined" 
												? "В любое время" 
												: item.end_time}
										</span>
									</div>

									<div className="text-xs text-muted-foreground">
										Прибытие: {formatTime(item.estimated_arrival)}
									</div>
								</div>
							</div>
						</div>
					</div>
				))}
			</div>

			{schedule.length > 0 && (
				<div className="mt-4 p-3 bg-secondary/20 rounded-lg">
					<div className="text-sm text-muted-foreground">
						<p className="font-medium mb-1">Статистика:</p>
						<p>• Всего встреч: {schedule.length}</p>
						<p>• Вовремя: {schedule.filter(item => item.status === 'on_time').length}</p>
						<p>• С опозданием: {schedule.filter(item => item.status === 'late').length}</p>
						<p>• Рано: {schedule.filter(item => item.status === 'early').length}</p>
					</div>
				</div>
			)}
		</Card>
	)
}
