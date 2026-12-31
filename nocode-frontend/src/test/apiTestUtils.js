export function successResponse(data = {}, meta = {}) {
  return {
    data: {
      success: true,
      data,
      error: null,
      meta,
    },
  };
}


export function errorResponse(message, options = {}) {
  const { status = 400, code = 'request_failed', details = null, data = null } = options;
  return {
    response: {
      status,
      data: {
        success: false,
        data,
        error: {
          message,
          code,
          details,
        },
        meta: {},
      },
    },
    message,
  };
}
