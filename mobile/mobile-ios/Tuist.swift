import ProjectDescription

let tuist = Tuist(
  fullHandle: "hongbo-miao/mobile-ios",
  project: .tuist(
    generationOptions: .options(
      optionalAuthentication: true,
      enableCaching: true
    )
  )
)
