package order

func RegisterRoutes(r *gin.Engine) {
	r.POST("/orders", handler.CreateOrder)
}
