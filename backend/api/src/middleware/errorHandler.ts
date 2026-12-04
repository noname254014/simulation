import type { ErrorRequestHandler, RequestHandler } from "express";
import mongoose from "mongoose";
import { HttpError } from "../lib/errors.js";

export const notFound: RequestHandler = (_req, _res, next) => {
  next(new HttpError(404, "NOT_FOUND", "The requested resource does not exist."));
};

export const errorHandler: ErrorRequestHandler = (
  error: unknown,
  _req,
  res,
  next,
) => {
  if (res.headersSent) {
    next(error);
    return;
  }

  let status = 500;
  let code = "INTERNAL";
  let detail = "An unexpected server error occurred.";

  if (error instanceof HttpError) {
    ({ status, code, message: detail } = error);
  } else if (error instanceof mongoose.Error.ValidationError) {
    status = 422;
    code = "VALIDATION_FAILED";
    detail = "One or more fields are invalid.";
  } else if (error instanceof mongoose.Error.CastError) {
    status = 400;
    code = "INVALID_ID";
    detail = "The supplied identifier is invalid.";
  } else if (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    error.code === 11000
  ) {
    status = 409;
    code = "DUPLICATE_RESOURCE";
    detail = "A resource with that unique value already exists.";
  } else if (
    typeof error === "object" &&
    error !== null &&
    "type" in error &&
    error.type === "entity.parse.failed"
  ) {
    status = 400;
    code = "INVALID_JSON";
    detail = "Request body must contain valid JSON.";
  } else if (
    typeof error === "object" &&
    error !== null &&
    "type" in error &&
    error.type === "entity.too.large"
  ) {
    status = 413;
    code = "PAYLOAD_TOO_LARGE";
    detail = "Request body exceeds the 64 KiB limit.";
  } else {
    console.error(
      "[api-error] Unexpected request failure",
      error instanceof Error ? error.stack : "Unknown error",
    );
  }

  res
    .status(status)
    .type("application/problem+json")
    .json({
      type: "about:blank",
      title: status >= 500 ? "Internal Server Error" : "Request Error",
      status,
      detail,
      code,
    });
};
