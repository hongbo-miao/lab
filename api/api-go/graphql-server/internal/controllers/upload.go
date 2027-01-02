package controllers

import (
	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/service/s3"
	"github.com/gin-gonic/gin"
	"github.com/rs/zerolog/log"
	"net/http"
)

func Upload(s3Client *s3.Client) gin.HandlerFunc {
	fn := func(c *gin.Context) {
		fileHeader, err := c.FormFile("file")
		if err != nil {
			log.Error().Err(err).Msg("c.FormFile")
			c.JSON(http.StatusInternalServerError, gin.H{
				"error": err.Error(),
			})
			return
		}
		file, err := fileHeader.Open()
		if err != nil {
			log.Error().Err(err).Msg("file.Open")
			c.JSON(http.StatusInternalServerError, gin.H{
				"error": err.Error(),
			})
			return
		}
		defer func() { _ = file.Close() }()

		ctx := c.Request.Context()
		bucketName := "production-hm-uploads"

		putObjectOutput, err := s3Client.PutObject(ctx, &s3.PutObjectInput{
			Bucket:        aws.String(bucketName),
			Key:           aws.String(fileHeader.Filename),
			Body:          file,
			ContentLength: aws.Int64(fileHeader.Size),
		})
		if err != nil {
			log.Error().Err(err).Msg("s3Client.PutObject")
			c.JSON(http.StatusInternalServerError, gin.H{
				"error": err.Error(),
			})
			return
		}

		c.JSON(http.StatusOK, gin.H{
			"bucket":    bucketName,
			"key":       fileHeader.Filename,
			"etag":      aws.ToString(putObjectOutput.ETag),
			"versionID": aws.ToString(putObjectOutput.VersionId),
		})
	}
	return fn
}
